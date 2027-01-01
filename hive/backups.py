"""Configuration exports. No restore function and no credentials in the UI response."""
from contextlib import contextmanager
import hashlib
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

import httpx
from router import Stop, check

SHARE_ROOT = Path("/share")
PORT = 49443
LIMIT = 32 * 1024 * 1024
URN = "urn:dslforum-org:service:DeviceConfig:1"
ACTION = "X_AVM-DE_GetConfigFile"


def certificate(host):
    # No authentication data is sent during the fingerprint probe.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with socket.create_connection((host, PORT), timeout=5) as conn:
        with ctx.wrap_socket(conn, server_hostname=host) as sock:
            return hashlib.sha256(sock.getpeercert(True)).hexdigest().upper()


def check_file(data):
    check(512 < len(data) <= LIMIT and b"CONFIGURATION EXPORT" in data.split(b"\n", 1)[0]
          and re.search(rb"(?m)^Password=[^\s]+", data[:4096])
          and re.search(rb"\*{4} END OF EXPORT [0-9a-fA-F]{8} \*{4}\s*\Z", data),
          "Unvollständige oder unbekannte Exportdatei. Bisherige Sicherungen bleiben erhalten.")


def download_target(root, box):
    """Keep the pinned box address, but use the export service port from SOAP."""
    values = [(node.text or "").strip() for node in root.iter()
              if node.tag.rsplit("}", 1)[-1].lower() == "newx_avm-de_configfileurl"]
    check(len(values) == 1 and values[0],
          "TR-064 liefert keine eindeutige Exportadresse. Rechte und Bestätigung prüfen.")
    raw = values[0]
    check(not re.search(r"[\x00-\x20\x7f\\#]", raw) and not raw.startswith("//"),
          "Downloadziel enthält unzulässige Zeichen oder einen Netzwerkpfad.")
    try:
        u = urlsplit(raw)
        port = u.port
        hostname = (u.hostname or "").lower().rstrip(".")
    except ValueError:
        raise Stop("Downloadziel hat ein ungültiges Adressformat.") from None
    host = box["host"]
    if u.scheme or u.netloc:
        check(u.scheme in ("https", "http") and hostname and "@" not in u.netloc,
              "Downloadziel hat ein unerwartetes Protokoll oder eingebettete Zugangsdaten.")
        name = str(box.get("name") or "").lower().rstrip(".")
        aliases = {host, "fritz.box", "fritzbox", "169.254.1.1"}
        if re.fullmatch(r"[a-z0-9_-]+", name):
            aliases.update((name, name + ".fritz.box"))
        if ":" in hostname:
            try:
                addr = ipaddress.IPv6Address(hostname)
                if addr.is_link_local or addr in ipaddress.IPv6Network("fc00::/7"):
                    aliases.add(hostname)
            except ValueError:
                pass
        check(hostname in aliases or re.fullmatch(r"[a-z0-9_-]+\.fritz\.box", hostname),
              f"Unbekannter Host im Downloadziel ({u.scheme.upper()}, Port {port or 'ohne Angabe'}).")
        check(port in (None, 443, 80) or 1024 <= port <= 65535,
              f"Unerwarteter Port im Downloadziel ({port}).")
    check(u.path and u.path != "/" and not u.path.startswith("//")
          and not any(x in (".", "..") for x in u.path.split("/")),
          "Downloadziel hat keinen gültigen Exportpfad.")
    # Keep escaping, ordering and duplicates in the short-lived query intact.
    # The temporary HTTPS server can listen on a separate port. Never
    # resolve an alias or carry credentials over plain HTTP.
    download_port = PORT if port in (None, 80, 49000) else port
    base = httpx.URL(f"https://{host}:{download_port}")
    path = "/" + u.path.lstrip("/")
    try:
        target = base.copy_with(path=path, query=u.query.encode("ascii") if u.query else None)
    except (ValueError, httpx.InvalidURL):
        raise Stop("Downloadziel hat ein ungültiges Pfadformat.") from None
    check((target.scheme, target.host, target.port or 443) == ("https", host, download_port),
          "Downloadziel weicht von der ausgewählten Box ab.")
    return target


def export(box, login, password):
    host = box["host"]
    pin = box.get("backup_pin")
    check(pin, "Zuerst Zertifikat bestätigen.")
    # Pin every connection, including reconnects after Digest challenges.
    class PinnedTLS(ssl.SSLContext):
        def wrap_socket(self, *args, **kwargs):
            s = super().wrap_socket(*args, **kwargs)
            if hashlib.sha256(s.getpeercert(True)).hexdigest().upper() != pin:
                s.close()
                raise Stop("TR-064-Zertifikat geändert. Fingerabdruck erneut prüfen.")
            return s
    tls = PinnedTLS(ssl.PROTOCOL_TLS_CLIENT)
    tls.check_hostname = False
    tls.verify_mode = ssl.CERT_NONE
    with httpx.Client(base_url=f"https://{host}:{PORT}", verify=tls, timeout=15,
                      auth=httpx.DigestAuth(box["user"], login), trust_env=False,
                      follow_redirects=False) as client:
        desc = ET.fromstring(client.get("/tr64desc.xml").raise_for_status().content)
        paths = [s.findtext("{*}controlURL", "") for s in desc.findall(".//{*}service")
                 if s.findtext("{*}serviceType") == URN]
        check(len(paths) == 1 and re.fullmatch(r"/upnp/control/[a-zA-Z0-9_-]+", paths[0]),
              "DeviceConfig ist nicht verfügbar.")
        body = ('<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
                's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
                f'<u:{ACTION} xmlns:u="{URN}"><NewX_AVM-DE_Password>{escape(password)}'
                f'</NewX_AVM-DE_Password></u:{ACTION}></s:Body></s:Envelope>')
        r = client.post(paths[0], content=body.encode(), headers={
            "Content-Type": 'text/xml; charset="utf-8"', "SOAPAction": f'"{URN}#{ACTION}"'})
        root = ET.fromstring(r.content)
        code = root.findtext(".//{*}errorCode", "")
        check(r.status_code == 200 and not code, "TR-064-Export abgelehnt" +
              (" (" + code + ")" if code.isdigit() else "") + ". Rechte und Bestätigung prüfen.")
        target = download_target(root, box)
        data = bytearray()
        with client.stream("GET", target, auth=httpx.DigestAuth(box["user"], login)) as resp:
            check(resp.status_code == 200,
                  f"Exportdownload abgelehnt (HTTP {resp.status_code}). Keine Weiterleitung ausgeführt.")
            for chunk in resp.iter_bytes():
                check(len(data) + len(chunk) <= LIMIT, "Export zu groß.")
                data.extend(chunk)
        check_file(data)
        return bytes(data)


def atomic(path, data):
    tmp = path.with_suffix("." + secrets.token_hex(12) + ".tmp")
    try:
        with open(tmp, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


class Store:
    def __init__(self, base, options):
        self.base = base
        self.password = options.get("backup_password") or ""
        self.shared = options.get("backup_storage") == "share"
        self.root = Path("/share/HIFE/Backups") if self.shared else base / "backups"
        self.interval = int(options.get("backup_hours", 24))
        self.keep = int(options.get("backup_keep", 10))
        self.age = int(options.get("backup_max_age", 24))
        self.days = int(options.get("backup_days") or 0)
        self.suffix = "-share" if self.shared else ""
        check(self.interval > 0 and self.keep > 0 and self.age > 0, "Sicherungsoptionen prüfen.")

    def config(self):
        return dict(path=str(self.root), interval=self.interval, keep=self.keep,
                    age=self.age, ready=len(self.password) >= 8)

    def metadata(self, b):
        key = b["mac"].replace(":", "").upper()
        check(re.fullmatch("[0-9A-F]{12}", key), "Ungültige Box-MAC.")
        return self.base / ("exports-" + key + self.suffix + ".json")

    def entries(self, b):
        p = self.metadata(b)
        return json.loads(p.read_bytes()) if p.exists() else []

    def path(self, b, entry):
        key = b["mac"].replace(":", "").upper()
        check(re.fullmatch(r"[a-zA-Z0-9_.-]+\.export", entry["file"]), "Dateiname ungültig.")
        p = self.root / key / entry["file"]
        check(not any(d.is_symlink() for d in (p, p.parent, self.root, self.root.parent)),
              "Keine symbolischen Links für Sicherungen zulässig.")
        return p

    def read(self, b, e):
        with open(self.path(b, e), "rb") as f:
            data = f.read(LIMIT + 1)
        check(hashlib.sha256(data).hexdigest() == e["id"], "Datei wurde verändert.")
        return data

    def current(self, b):
        try:
            for e in self.entries(b):
                if 0 <= time.time() - e["time"] <= self.age * 3600:
                    try:
                        self.read(b, e)
                        return e["time"]
                    except (Stop, OSError):
                        continue
        except (ValueError, KeyError, OSError, Stop):
            pass
        return None

    def save(self, b, data, firmware):
        check_file(data)
        now = int(time.time())
        stamp = datetime.fromtimestamp(now, timezone.utc).strftime("%Y%m%d-%H%M%SZ")
        slug = re.sub(r"[^a-zA-Z0-9_.-]", "_", b["name"])[:48]
        token = secrets.token_hex(8)
        entry = dict(time=now, size=len(data), firmware=firmware,
                     file=f"{slug}-{stamp}-{token}.export", token=token,
                     id=hashlib.sha256(data).hexdigest())
        entries = self.entries(b)
        p = self.path(b, entry)
        p.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        atomic(p, data)
        self.read(b, entry)
        entries.insert(0, entry)
        atomic(self.metadata(b), json.dumps(entries).encode())
        for index, old in enumerate(entries[1:], 1):
            if index >= self.keep or (self.days and now - old["time"] >= self.days * 86400):
                self.delete(b, old["token"])
        return entry

    def find(self, b, token):
        for e in self.entries(b):
            if e["token"] == token:
                return e
        raise Stop("Sicherung nicht mehr vorhanden.")

    def delete(self, b, token):
        e = self.find(b, token)
        p = self.path(b, e)
        if p.exists():
            self.read(b, e)
            p.unlink()
        atomic(self.metadata(b), json.dumps([x for x in self.entries(b) if x != e]).encode())


def mounted_smb(fd, path):
    """Match the opened directory to the exact CIFS mount, including bind mounts."""
    info = Path(f"/proc/self/fdinfo/{fd}").read_text()
    mount = re.search(r"(?m)^mnt_id:\s*(\d+)$", info)
    if not mount:
        return False
    for line in Path("/proc/self/mountinfo").read_text(errors="replace").splitlines():
        left, _, right = line.partition(" - ")
        fields = left.split()
        if fields[0] == mount[1]:
            return (fields[4] == str(path) and right.split()[0] in ("cifs", "smb3"))
    return False


class Archive(Store):
    """One primary archive, with an optional independent copy on a HA share."""
    def __init__(self, base, options):
        super().__init__(base, options)
        self.mount = (options.get("backup_smb") or "").strip()
        self.remote = Store(base, dict(backup_keep=options.get("backup_smb_keep") or 30,
                                       backup_days=options.get("backup_smb_days") or 0,
                                       backup_max_age=self.age))
        self.remote.suffix = "-smb-" + hashlib.sha256(self.mount.encode()).hexdigest()[:20]
        self.primary = "Share" if self.shared else "Intern"

    def config(self):
        return dict(super().config(), primary=self.primary, days=self.days,
                    smb=self.mount, smb_keep=self.remote.keep, smb_days=self.remote.days)

    @contextmanager
    def target(self, destination):
        if destination == "primary":
            yield self
            return
        check(destination == "smb" and self.mount, "SMB-Ziel nicht eingerichtet.")
        check(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,62}", self.mount),
              "Nur den HA-Freigabenamen eintragen, ohne Pfad oder Server.")
        check(not self.shared or self.mount.lower() != "hife",
              "Bei der Freigabe HIFE bitte private als erstes Ziel wählen.")
        path = SHARE_ROOT / self.mount
        flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
        try:
            fd = os.open(path, flags)
        except OSError:
            raise Stop("SMB-Freigabe in Home Assistant nicht erreichbar.") from None
        try:
            check(mounted_smb(fd, path), "Kein SMB-Mount am gewählten HA-Freigabeordner.")
            # Keep the verified mount pinned across a disconnect or remount.
            self.remote.root = Path(f"/proc/self/fd/{fd}/HIFE/Backups")
            yield self.remote
        finally:
            os.close(fd)

    def targets(self):
        return ["primary", "smb"] if self.mount else ["primary"]

    def save_all(self, b, data, firmware):
        check_file(data)
        results = {}
        for dest in self.targets():
            try:
                with self.target(dest) as store:
                    store.save(b, data, firmware)
                results[dest] = ""
            except Exception as exc:
                results[dest] = str(exc) if isinstance(exc, Stop) else "Speichern oder Prüfen fehlgeschlagen."
        b["backup_results"] = results
        names = {"primary": self.primary, "smb": "SMB"}
        if any(results.values()):
            raise Stop(" · ".join(names[k] + " – " + (v or "gesichert") for k, v in results.items()))

    def describe(self, b, dest, verify=True):
        store = self.remote if dest == "smb" else self
        error = b.get("backup_results", {}).get(dest, "")
        current, files = None, []
        try:
            files = store.entries(b)
            if verify:
                with self.target(dest) as target:
                    current = target.current(b)
        except Exception as exc:
            error = str(exc) if isinstance(exc, Stop) else "Speicher nicht lesbar."
        return dict(key=dest, label=self.primary if dest == "primary" else "SMB",
                    current=current, files=files, error=error, verified=verify)
