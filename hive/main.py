import contextlib
import backups
import cleanup
from topology import fritz_models, views, repeater_identity
import ipaddress
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

from roles import detect, lookup, resolve, operating_mode
from concurrent.futures import ThreadPoolExecutor
from router import Stop, check, connect, normalize, compact_row

app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
ha = os.getenv("INGRESS") == "1"
demo = os.getenv("DEMO") == "1" and not ha
folder = Path("/data" if ha else os.getenv("HIVE_DATA", ".hive"))
folder.mkdir(mode=0o700, exist_ok=True)
config = folder / "boxes.json"
boxes = (
    {} if demo or not config.exists() else json.loads(config.read_text(encoding="utf8"))
)
keys = {}
# Keep encrypted values outside the dictionaries used for UI and topology responses.
stored = {host: b.pop("_sealed") for host, b in boxes.items() if "_sealed" in b}


def cipher(create=False):
    from cryptography.fernet import Fernet
    path = folder / "hife.key"
    if create and not path.exists():
        check(not stored, "Schlüssel fehlt. Gespeicherte Zugänge zuerst entfernen.")
        with open(path, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
            f.write(Fernet.generate_key())
    return Fernet(path.read_bytes())


def identity(b):
    return [b["host"], b["mac"], b["user"]]


def seal(b, password):
    payload = json.dumps([identity(b), password]).encode()
    return cipher(True).encrypt(payload).decode("ascii")


def saved_password(b):
    try:
        binding, value = json.loads(cipher().decrypt(stored[b["host"]].encode()))
        check(binding == identity(b) and value, "Ungültige Zuordnung.")
        return value
    except Exception:
        raise Stop("Gespeicherter Zugang nicht lesbar. Bitte neu anmelden.") from None


def restore():
    for h, b in boxes.items():
        if h in stored and not b.get("paused"):
            try:
                keys[h] = saved_password(b)
            except Stop:
                b["paused"] = True


if not demo:
    restore()

plans = {}
# Short-lived process cache, never persisted. Access is serialized by lock.
snapshot = None
lock = threading.Lock()
if demo:
    from simulation import boxes, connect, detect, keys, lookup


def save():
    if not demo:
        temp = config.with_suffix(".tmp")
        records = {h: dict(b, _sealed=stored[h]) if h in stored else b for h, b in boxes.items()}
        temp.write_text(json.dumps(records), encoding="utf8")
        temp.replace(config)


@app.middleware("http")
async def guard(req: Request, nextcall):
    if ha:
        allowed = req.client.host == "172.30.32.2"
    else:
        allowed = req.client.host in ("127.0.0.1", "::1") and req.headers.get(
            "host", ""
        ).split(":")[0] in ("localhost", "127.0.0.1")
    if not allowed or (req.method != "GET" and req.headers.get("x-hive") != "1"):
        return JSONResponse({"error": "Zugriff gesperrt"}, 403)
    r = await nextcall(req)
    r.headers["Cache-Control"] = "no-store"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'; object-src 'none'"
    )
    return r


@app.get("/")
def index():
    return FileResponse("index.html")


@app.get("/{asset}")
def files(asset: str):
    if asset in ("ui.js", "style.css", "icon.png"):
        return FileResponse(asset)
    return JSONResponse({}, 404)


def ip(value):
    addr = ipaddress.IPv4Address(value)
    check(
        any(
            addr in ipaddress.ip_network(net)
            for net in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")
        )
        and addr not in ipaddress.ip_network("172.30.32.0/23"),
        "Private Heimnetzadresse erforderlich.",
    )
    return addr


def goodmac(value):
    return (
        re.fullmatch("(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}", value)
        and value != "00:00:00:00:00:00"
        and not int(value[:2], 16) % 2
    )


def macs(row):
    return {row["mac"].upper()} | {
        x.strip().upper() for x in row["maclist"].split(",") if x.strip()
    }


def display_inventory(c, b):
    rows, models = c.display_rows() if hasattr(c, "display_rows") else (c.rows(), {})
    return inventory(c, b, rows), models


def inventory(c, b, rows=None):
    if rows is None:
        rows = c.rows()
    own = [x for x in rows if x["ip"] == b["host"]]
    check(
        len(own) == 1 and goodmac(own[0]["mac"]),
        "Box nicht eindeutig in eigener Liste.",
    )
    mac = own[0]["mac"].upper()
    check(b.get("mac", mac) == mac, "MAC der Box hat sich geändert.")
    b["mac"] = mac
    b["name"] = own[0]["name"] or b["host"]
    return rows


def app_options():
    """Read HA option groups and still accept flat files from older versions."""
    raw = json.loads((folder / "options.json").read_bytes())
    result = {}
    groups = {
        "fritzbox": ("allowed_boxes", "read_only", "accounts", "fixed_source",
                     "allowed_directions", "allow_auto_apply", "max_changes"),
        "backup": ("backup_password", "backup_storage", "backup_hours",
                   "backup_keep", "backup_max_age", "backup_days", "backup_smb",
                   "backup_smb_keep", "backup_smb_days"),
    }
    for section, fields in groups.items():
        values = raw.get(section, raw)
        check(isinstance(values, dict), "App-Konfiguration prüfen.")
        for key in fields:
            if key in values:
                result[key] = values[key]
            elif key in raw:
                result[key] = raw[key]
    return result


def policy():
    if not ha:
        return {}
    options = app_options()
    return {k: options[k] for k in ("allowed_boxes", "allowed_directions", "read_only",
            "allow_auto_apply", "max_changes", "fixed_source") if k in options}


def allowed(host, options):
    value = options.get("allowed_boxes") or ""
    return not value.strip() or host in [s.strip() for s in value.split(",")]


def last_sync():
    path = folder / "sync.json"
    if ha and path.exists():
        try:
            return json.loads(path.read_text(encoding="utf8"))
        except (OSError, ValueError):
            return {"error": "Protokoll nicht lesbar.", "changes": [], "skipped": [], "same": 0}


def status(focus=None, report=lambda i: None, loaded=None):
    settings = policy()
    def read(pair):
        h, b = pair
        item = dict(b, rows=[], locked=h not in keys, remembered=h in stored)
        if not allowed(h, settings):
            item.update(locked=True, error="Box durch IP-Freigabeliste gesperrt.")
            return item
        if h in keys:
            try:
                if h == focus:
                    rows, models, mode = loaded
                    roles = detect(b, keys[h], report, mode=mode)
                else:
                    with connect(b, keys[h]) as c:
                        rows, models = display_inventory(c, b)
                        mode = operating_mode(c)
                    roles = detect(b, keys[h], mode=mode)
                item.update(b, rows=rows, profile_models=models, **roles)
                item["compact"] = any(r.get("compact") for r in rows)
            except Exception as e:
                item["error"] = (
                    str(e)
                    if isinstance(e, Stop)
                    else "Abfrage fehlgeschlagen. Verbindung und FRITZ!OS prüfen."
                )
                keys.pop(h, None)
                if h in stored:
                    b["paused"] = True
                item["locked"] = True
        return item

    with ThreadPoolExecutor(max_workers=4) as pool:
        items = list(pool.map(read, boxes.items()))
    if any(b.get("paused") and b["host"] in stored for b in items):
        save()
    report(7)
    resolve(items)
    mark_returns(items)
    global snapshot
    result = dict(boxes=items, demo=demo, models=fritz_models(items), maps=views(items), assistant=ha,
                  settings=settings, sync=last_sync(),
                  captured=int(time.time() * 1000))
    if ha:
        store = archive()
        result["backup_config"] = store.config()
        for item in items:
            if item.get("firmware"):
                boxes[item["host"]]["backup_version"] = item["firmware"]
            item["backup"] = backup_info(store, item, verify_smb=False)
    snapshot = (time.monotonic(), result)
    return result


def details(c, row):
    d = c.rest(row["UID"])
    check((compact_row(d) if row.get("compact") else normalize(d)) == row, "Liste und Detaildaten weichen ab. Neu laden.")
    groups = (d.get("iplist") if row.get("compact") else d["iplist"]) or []
    check(isinstance(groups, list), "Unbekannte IP-Liste.")
    ips = sorted(
        {x["ip"] for g in groups for x in g["entry"] if x["addrtype"] == "IPv4"}
    )
    return d, ips


def repeater(row, d):
    return bool(
        re.search(
            r"(?:^|[- ])rpt[-_ ]?\d+|repeater",
            " ".join([row["name"], row["friendly_name"], str(d.get("modelname", ""))]),
            re.I,
        )
    )


def reservation_ip(b, roles, rows, row, value):
    try:
        addr = ip(value)
    except ValueError:
        raise Stop("Gültige IPv4-Adresse eingeben.") from None
    check(roles["mask"], "Subnetzmaske fehlt.")
    net = ipaddress.ip_network(b["host"] + "/" + roles["mask"], strict=False)
    check(
        addr in net
        and addr not in (net.network_address, net.broadcast_address)
        and str(addr) not in boxes,
        "Ungültige Zieladresse.",
    )
    check(
        not any(x["ip"] == str(addr) and x != row for x in rows),
        "Ziel-IP schon zugeordnet.",
    )
    if str(addr) != row["ip"]:
        check(
            str(addr) not in roles.get("reserved", []),
            "Adresse laut TR-064 reserviert.",
        )
        check(
            lookup(b["host"], str(addr), True) == [],
            "PTR vorhanden oder DNS-Abfrage fehlgeschlagen.",
        )
    return addr


def check_peer_profiles(b, mac, addr):
    # A missing server record may still have a conflicting peer on the Mesh Master.
    for h, peer in boxes.items():
        if h == b["host"] or not allowed(h, policy()) or h not in keys:
            continue
        with connect(peer, keys[h]) as other:
            peers = inventory(other, peer)
            hits = [x for x in peers if mac in macs(x)]
            check(len(hits) <= 1, f"{h} · MAC in mehreren Profilen.")
            check(not any(x["ip"] == addr and x not in hits for x in peers),
                  f"{h} · Ziel-IP schon zugeordnet.")
            if hits:
                x = hits[0]
                check(x["mac"].upper() == mac and macs(x) == {mac} and not x.get("vpn")
                      and not re.search(r"fritz!|(?:^|[- ])rpt[-_ ]?[0-9]+|repeater",
                                        x["name"] + " " + x["friendly_name"], re.I),
                      f"{h} · Mehrdeutiges oder geschütztes Profil.")
                d, ips = details(other, x)
                check(not d.get("nexuspeer_UID") and not re.search("fritz!|repeater", str(d.get("modelname")), re.I),
                      f"{h} · Infrastrukturprofil geschützt.")
                check(not (set(ips + [x["ip"]]) - {"", addr}),
                      f"{h} · Abweichende IPv4-Zuordnung für diese MAC. Zuerst prüfen.")


def confirm_reservation(c, b, plan):
    mac = plan["before"]["mac"].upper()
    addr = plan["body"]["ip"]
    rows = inventory(c, b)
    hits = [x for x in rows if mac in macs(x) or x["ip"] == addr]
    message = "Reservierung nicht eindeutig bestätigt. Profil auf der DHCP-Box prüfen."
    check(len(hits) == 1, message)
    x = hits[0]
    check(x["mac"].upper() == mac and macs(x) == {mac} and x["ip"] == addr
          and x["static_dhcp"] == "1" and not x.get("vpn")
          and (plan["method"] == "POST" or x["UID"] == plan["before"]["UID"]), message)
    _, ips = details(c, x)
    check(ips == [addr], message)


def inspect_target(c, b, req, target, rows=None):
    if rows is None:
        rows = inventory(c, b)
    if req["op"] == "reserve" and target["uid"] == "":
        mac = req["mac"]
        check(goodmac(mac) and mac == mac.upper(), "Ungültige Geräte-MAC.")
        check(not any(mac == v["mac"].upper() for v in boxes.values()), "Verwaltete Box geschützt.")
        check(not any(mac in macs(x) for x in rows), "MAC bereits bekannt. Liste aktualisieren.")
        roles = detect(b, keys[b["host"]], mode=operating_mode(c))
        check(roles["dhcp"] is True, "DHCP-Server nicht bestätigt.")
        before = dict(mac=mac, ip="", UID="", active="0")
        addr = str(reservation_ip(b, roles, rows, before, req["value"]))
        check_peer_profiles(b, mac, addr)
        return dict(box=b["host"], before=before, ipv4=[], method="POST",
                    body=dict(mac=mac, ip=addr, static_dhcp="1"), repeater=False, reservation=None)
    matches = [r for r in rows if r["UID"] == target["uid"]]
    check(
        len(matches) == 1 and matches[0] == target["row"],
        "Gerät wurde geändert. Bitte neu laden.",
    )
    row = matches[0]
    check(not row.get("compact"), "Reduziertes Repeaterprofil. Für inaktive Geräte Mesh-Bereinigung verwenden.")
    mac = row["mac"].upper()
    deleting = req["op"] == "delete"
    d, ips = details(c, row)
    retire = deleting and repeater(row, d)
    aliases = macs(row)
    check(
        goodmac(mac)
        and mac == req["mac"]
        and (aliases == {mac} or (retire and all(goodmac(a) for a in aliases))),
        "Mehrere oder unklare MAC-Adressen. Manuell prüfen.",
    )
    check(
        not any(aliases & macs(x) for x in rows if x != row),
        "MAC in mehreren Profilen.",
    )
    check(
        not aliases.intersection(v["mac"] for v in boxes.values())
        and row["ip"] not in boxes,
        "Verwaltete Box geschützt.",
    )
    if deleting:
        check(not set(ips).intersection(boxes), "Verwaltete Box geschützt.")
    check(
        retire
        or (
            not d.get("nexuspeer_UID")
            and not re.search(
                r"fritz!|(?:^|[- ])rpt[-_ ]?\d+|repeater",
                str(d.get("modelname", "")) + " " + row["name"],
                re.IGNORECASE,
            )
        ),
        "Mesh- oder Infrastrukturprofil geschützt.",
    )
    check(
        not row["ip"] or not any(x != row and x["ip"] == row["ip"] for x in rows),
        "IP mehrfach belegt.",
    )
    flags = d["modification_flags"].split(",")
    op = req["op"]
    body = {}
    if op == "name":
        name = req["value"].strip()
        check(
            re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", name),
            "1–63 Zeichen, Buchstaben ohne Umlaute, Ziffern und Bindestrich.",
        )
        check("friendly_name_editable" in flags, "Name nicht bearbeitbar.")
        check(
            not any(
                name.lower() in [x["name"].lower(), x["friendly_name"].lower()]
                for x in rows
                if x != row
            ),
            "Name bereits vergeben.",
        )
        body = {"friendly_name": name}
    elif op in ("reserve", "release"):
        roles = detect(b, keys[b["host"]], mode=operating_mode(c))
        check(roles["dhcp"] is True, "DHCP-Server nicht bestätigt.")
        check(
            not row.get("vpn") and row["static_dhcp"] in ("0", "1")
            and ((row["ip"] and set(ips) == {row["ip"]}) or
                 (op == "reserve" and not row["ip"] and not ips and row["static_dhcp"] == "0")),
            "Keine eindeutige IPv4-Zuordnung.",
        )
        if op == "release":
            check(row["static_dhcp"] == "1", "Keine Reservierung.")
            body = {"static_dhcp": "0"}
        else:
            addr = reservation_ip(b, roles, rows, row, req["value"])
            if not row["ip"]:
                check_peer_profiles(b, mac, str(addr))
            body = {"ip": str(addr), "static_dhcp": "1"}
    elif deleting:
        release_first = row["static_dhcp"] == "1" and req.get("with_dhcp") is True
        if release_first:
            # Reuse the complete release guard, including the single-IP and MAC checks.
            original = inspect_target(c, b, dict(req, op="release"), target, rows)
            check(original["ipv4"] == ips and row["ip"], "Reservierungs-IP unklar.")
            ip(row["ip"])
        check(
            row["active"] in ("0", "1") and (row["static_dhcp"] == "0" or release_first),
            "Reservierung oder Aktivitätsstatus geändert. Neu laden.",
        )
        for k in (
            "blocked",
            "myfritz_enabled",
            "igd_fw_cnt_pcp",
            "igd_fw_cnt_upnp",
            "allow_pcp_and_upnp",
            "manu_name",
        ):
            if k == "manu_name" and str(d.get(k)) == "1":
                continue
            check(str(d.get(k)) == "0", "Schutz oder unbekannter Wert bei " + k)
        for k in (
            "mesh_UIDs",
            "nexuspeer_UID",
            "forwardrules_UIDs",
            "ipv6firewallrules_UIDs",
            "user_UIDs",
            "wlan_UIDs",
        ):
            if (k in ("wlan_UIDs", "mesh_UIDs") or (retire and k == "nexuspeer_UID")) and isinstance(d.get(k), (str, list)):
                continue
            check(
                k in d and d[k] in ("", []), "Zuordnung oder unbekannter Wert bei " + k
            )
        check(
            ("device_deleteable" in flags and str(d["deleteable"]) == "1")
            or (
                "device_deleteable_with_config_change" in flags
                and str(d["deleteable"]) in ("2", "4")
            ),
            "Profil mit Sonderkonfiguration geschützt.",
        )
    else:
        raise Stop("Aktion unbekannt.")
    return dict(
        box=b["host"],
        before=row,
        reservation=row["ip"] if deleting and row["static_dhcp"] == "1" else None,
        ipv4=ips,
        body=body,
        method="DELETE" if deleting else "PUT",
        repeater=retire,
        links={
            k: d.get(k)
            for k in (
                "mesh_UIDs",
                "nexuspeer_UID",
                "wlan_UIDs",
                "modelname",
                "manu_name",
                "deleteable",
            )
        }
        if deleting
        else {},
        flags=flags,
    )


# Access under the same lock as status and apply. Never persist diagnostic history.
deletions = {}


def verify_delete(c, b, p):
    old = p["before"]
    try:
        current = inventory(c, b)
    except Exception:
        raise Stop("Löschung gesendet, Rücklesen fehlgeschlagen. Geräteliste aktualisieren.") from None
    check(all(r["UID"] != old["UID"] for r in current),
          "Löschung nicht bestätigt. Alte Profil-ID noch vorhanden · " + old["UID"])
    key = (b["host"], b["mac"], old["mac"].upper())
    deletions.pop(key, None)
    deletions[key] = dict(uid=old["UID"], wlan=p["links"].get("wlan_UIDs"),
                          at=int(time.time()*1000), expires=time.monotonic()+86400)
    if len(deletions)>256:
        del deletions[next(iter(deletions))]
    return "Profil entfernt · " + old["UID"]


def mark_returns(items):
    now = time.monotonic()
    for key, event in list(deletions.items()):
        if event["expires"] <= now:
            del deletions[key]
    for b in items:
        if b.get("locked") or b.get("error"):
            continue
        found = {}
        for r in b["rows"]:
            for addr in sorted(macs(r)):
                event = deletions.get((b["host"], b["mac"], addr))
                if event:
                    found.setdefault(r["UID"], []).append(dict(
                        uid=event["uid"], wlan=event["wlan"], at=event["at"],
                        mac=addr, alias=addr != r["mac"].upper()))
        b["returns"] = found


def remove_reserved(jobs, request_for):
    """Release verified leases first. Keep reserved profiles until last."""
    messages, attempts, removed = [], [], set()
    if not demo:
        path = folder / ("delete-" + secrets.token_hex(12) + ".json")
        with path.open("x", encoding="utf8") as f:
            json.dump([p for _, _, _, p in jobs], f)
            f.flush()
            os.fsync(f.fileno())

    def lease(job, op):
        c, b, t, p = job
        req = dict(request_for(t), op=op, value=p["reservation"])
        return inspect_target(c, b, req, t)

    try:
        prepared = []
        for job in jobs:
            c, b, t, p = job
            if not p.get("reservation"):
                prepared.append(job)
                continue
            check(lease(job, "release")["ipv4"] == p["ipv4"], "Reservierung geändert.")
            attempts.append(job)
            c.rest(t["uid"], "PUT", {"static_dhcp": "0"})
            after = dict(t, row=dict(t["row"], static_dhcp="0"))
            updated = inspect_target(c, b, request_for(after), after)
            check(updated["ipv4"] == p["ipv4"] and
                  all(updated["links"][k] == v for k,v in p["links"].items() if k != "deleteable"),
                  "Profil nach Aufhebung verändert.")
            messages.append(b["host"] + " · Aufhebung bestätigt")
            prepared.append((c, b, after, updated))
        released = {a[1]["host"] for a in attempts}
        for c, b, t, p in sorted(prepared, key=lambda j: j[1]["host"] in released):
            check(inspect_target(c, b, request_for(t), t) == p, "Profil geändert.")
            c.rest(t["uid"], "DELETE")
            msg = verify_delete(c, b, p)
            removed.add(b["host"])
            messages.append(b["host"] + " · " + msg)
    except Exception as exc:
        messages.append(b["host"] + " · " + (str(exc) if isinstance(exc, Stop) else "Status unklar.")
                        + " Weitere Löschungen gestoppt.")
        for job in attempts:
            c, b, t, p = job
            prefix = b["host"] + " · " + p["reservation"] + " · "
            if b["host"] in removed:
                messages.append(prefix + "Profil bereits gelöscht. Manuell prüfen.")
                continue
            try:
                current = [r for r in inventory(c, b) if r["UID"] == t["uid"]]
                if current == [t["row"]]:
                    check(lease(job, "release")["ipv4"] == p["ipv4"], "Abweichung")
                    messages.append(prefix + "Reservierung weiterhin vorhanden.")
                    continue
                after = dict(t, row=dict(t["row"], static_dhcp="0"))
                plan = lease((c, b, after, p), "reserve")
                check(plan["ipv4"] == p["ipv4"], "IP geändert.")
                c.rest(t["uid"], "PUT", plan["body"])
                check(lease(job, "release")["ipv4"] == p["ipv4"], "Abweichung")
                messages.append(prefix + "Reservierung wiederhergestellt.")
            except Exception:
                messages.append(prefix + "Wiederherstellung nicht bestätigt. Profil und IP manuell prüfen.")
    return dict(ok=len(removed)==len(jobs), completed=len(removed), total=len(jobs), messages=messages)


def mesh_cleanup(req, expect=None):
    import sys
    return cleanup.run(sys.modules[__name__], req, expect)


def change(req, expect=None):
    settings = policy()
    check(not settings.get("read_only"), "Nur-Lese-Modus aktiv. Änderungen an Boxen sind gesperrt.")
    targets = req["targets"]
    check(
        0 < len(targets) <= len(boxes)
        and len({t["box"] for t in targets}) == len(targets),
        "Zielauswahl prüfen.",
    )
    deleting = req["op"] == "delete"
    check(req["op"] in ("name", "delete") or len(targets) == 1, "Nur ein Ziel zulässig.")
    if deleting:
        check(goodmac(req["mac"]), "Ungültige Haupt-MAC.")
        check(all(h in keys for h in boxes), "Vor dem Löschen alle Boxen entsperren.")
    mixed = deleting and len({t["row"]["mac"].upper() for t in targets}) > 1
    if mixed:
        signature = repeater_identity(targets[0]["row"])
        check(signature and req["mac"] in {t["row"]["mac"].upper() for t in targets}
              and all(repeater_identity(t["row"]) == signature for t in targets),
              "Unterschiedliche Geräteprofile. Zuordnung prüfen.")

    def target_request(t):
        return dict(req, mac=t["row"]["mac"].upper()) if mixed else req

    result = []
    with contextlib.ExitStack() as stack:
        jobs = []
        sessions = {}
        requested = {t["box"]: t for t in targets}
        check(requested.keys() <= boxes.keys(), "Boxliste geändert. Neu laden.")
        # Discover missing or unexpected matches even on boxes hidden by the UI filter.
        hosts = boxes if deleting else requested
        check(all(allowed(h, settings) for h in hosts), "Box durch IP-Freigabeliste gesperrt.")
        for h in hosts:
            b = boxes[h]
            t = requested.get(h)
            try:
                c = stack.enter_context(connect(b, keys[h]))
                sessions[h] = c
                rows = inventory(c, b)
                if deleting:
                    if mixed:
                        check(not any((x["ip"] == signature[0] or macs(x) & macs(targets[0]["row"]))
                                      and (not t or x != t["row"]) for x in rows),
                              "Konkurrierendes Repeaterprofil.")
                    hits = [x for x in rows if req["mac"] in macs(x)]
                    if not hits and t is None:
                        continue
                    check(t and hits == [t["row"]] and hits[0]["mac"].upper() == target_request(t)["mac"],
                          "Zuordnung fehlt, ist mehrdeutig oder hat sich geändert. Neu laden.")
                    # Reduced profiles are read-only here. Keep their live snapshot in
                    # the confirmation plan, never in the write or reservation jobs.
                    row = hits[0]
                    if row.get("compact"):
                        check(not row.get("vpn") and row["UID"] == t["uid"]
                              and row["ip"] not in boxes
                              and not macs(row).intersection(v["mac"] for v in boxes.values())
                              and (mixed or macs(row) == {req["mac"]}),
                              "Geschütztes oder mehrdeutiges Repeaterprofil.")
                        result.append(dict(box=h, before=row, method="SKIP", repeater=False,
                                           ipv4=[], reservation=None,
                                           reason="Reduziertes Profil bleibt erhalten. Für inaktive Geräte ist die Mesh-Bereinigung verfügbar."))
                        continue
                preview = inspect_target(c, b, target_request(t), t, rows)
            except Stop as e:
                raise Stop(f"{h} · {e}") from None
            except Exception:
                raise Stop(f"{h} · Live-Prüfung fehlgeschlagen. Keine Änderung.") from None
            result.append(preview)
            jobs.append((c, b, t, preview))
        if deleting:
            check(jobs, "Nur reduzierte Profile. Für inaktive Geräte Mesh-Bereinigung verwenden.")
            # Do not silently drop aliases that identify another profile on a peer.
            aliases = set().union(*(macs(p["before"]) for p in result)) - {req["mac"]}
            if aliases:
                for h, b in boxes.items():
                    c = sessions[h]
                    check(not any(x != requested.get(h, {}).get("row") and aliases & macs(x)
                                  for x in inventory(c, b)), "MAC-Alias auf anderer Box belegt.")
        if expect is None:
            return result
        check(expect == result, "Zustand geändert. Vorschau erneuern.")
        if deleting and any(p["reservation"] for p in result):
            return remove_reserved(jobs, target_request)
        messages = []
        completed = 0
        for c, b, t, p in jobs:
            try:
                check(inspect_target(c, b, target_request(t), t) == p, "Profil geändert.")
                if not demo:
                    with (folder / "journal.jsonl").open("a", encoding="utf8") as f:
                        f.write(json.dumps(dict(time=time.time(), plan=p)) + "\n")
                if p["method"] == "POST":
                    c.create_reservation(p["body"])
                else:
                    c.rest(t["uid"], p["method"], p["body"] or None)
                msg = verify_delete(c, b, p) if p["method"] == "DELETE" else ""
                if req["op"] == "reserve" and not p["before"]["ip"]:
                    confirm_reservation(c, b, p)
                    msg = "MAC, IPv4 und Reservierung bestätigt"
                elif p["method"] == "PUT":
                    after = c.rest(t["uid"])
                    check(
                        after["mac"] == p["before"]["mac"]
                        and all(str(after.get(k)) == v for k, v in p["body"].items()),
                        "HTTP 200, Zielwerte noch nicht bestätigt. Profil prüfen.",
                    )
                    msg = "Zielwerte zurückgelesen"
                messages.append(b["host"] + " · " + msg)
                completed += 1
            except Exception as e:
                messages.append(
                    b["host"]
                    + " · "
                    + (str(e) if isinstance(e, Stop) else "Status unklar. Neu laden.")
                    + " Weitere Schritte gestoppt."
                )
                break
    if completed < len(jobs):
        messages.extend(j[1]["host"] + " · Nicht ausgeführt" for j in jobs[completed+1:])
    return dict(ok=completed == len(jobs), completed=completed, total=len(jobs), messages=messages)


def archive():
    return backups.Archive(folder, app_options())


def backup_info(store, b, verify_smb=True):
    targets = [store.describe(b, k, verify_smb or k == "primary") for k in store.targets()]
    return dict(auto=bool(b.get("backup_auto")), error=b.get("backup_error"),
                pinned=bool(b.get("backup_pin")), current=targets[0]["current"],
                targets=targets)


def make_backup(store, b):
    global snapshot
    h = b["host"]
    check(h in keys and allowed(h, policy()), "Box gesperrt oder nicht freigegeben.")
    check(store.config()["ready"], "Sicherungskennwort in den App-Optionen setzen (mindestens 8 Zeichen).")
    check(b.get("backup_pin"), "Zertifikat zuerst bestätigen.")
    snapshot = None
    b["backup_attempt"] = int(time.time())
    b.pop("backup_results", None)
    try:
        with connect(b, keys[h]) as c:
            inventory(c, b)
        data = backups.export(b, keys[h], store.password)
        match = re.search(rb"(?m)^FirmwareVersion=([0-9.A-Za-z_-]+)", data[:4096])
        firmware = match[1].decode() if match else b.get("backup_version", "")
        store.save_all(b, data, firmware)
        b.pop("backup_error", None)
    except Exception as exc:
        b["backup_error"] = str(exc) if isinstance(exc, Stop) else (
            "Speicherzugriff fehlgeschlagen." if isinstance(exc, OSError) and not isinstance(exc, TimeoutError)
            else "Export fehlgeschlagen. TR-064, HTTPS, Benutzerrechte und zusätzliche Bestätigung prüfen.")
        raise Stop(b["backup_error"]) from None
    finally:
        save()


def schedule():
    while True:
        for host in list(boxes.copy()):
            with lock:
                try:
                    b = boxes.get(host)
                    if not b or not b.get("backup_auto") or host not in keys:
                        continue
                    store = archive()
                    if not allowed(host, policy()) or not store.config()["ready"]:
                        continue
                    files = store.entries(b)
                    now = time.time()
                    if files and now - files[0]["time"] < store.interval * 3600:
                        continue
                    if now - b.get("backup_attempt", 0) >= 3600:
                        make_backup(store, b)
                except Exception:
                    print("Automatische Sicherung fehlgeschlagen. Sicherungsstatus prüfen.", flush=True)
        time.sleep(60)


def backup_action(q):
    global snapshot
    check(ha, "Sicherungen benötigen die Home-Assistant-App.")
    store = archive()
    action = q["action"]
    if action == "backup_list":
        return dict(config=store.config(), items={h: backup_info(store, b) for h, b in boxes.items()})
    h = str(ip(q["host"]))
    b = boxes[h]
    check(b["mac"] == q.get("mac"), "Box geändert. Ansicht aktualisieren.")
    snapshot = None
    if action in ("backup_delete", "backup_download"):
        with store.target(q.get("destination", "primary")) as target:
            if action == "backup_delete":
                target.delete(b, q["file"])
            else:
                from fastapi.responses import Response
                e = target.find(b, q["file"])
                return Response(target.read(b, e), media_type="application/octet-stream",
                                headers={"Content-Disposition": 'attachment; filename="' + e["file"] + '"'})

    elif action == "backup_toggle" and q.get("enabled") is False:
        b["backup_auto"] = False
        b.pop("backup_error", None)
        save()
    else:
        check(h in keys and allowed(h, policy()), "Box gesperrt oder nicht freigegeben.")
        if action == "backup_probe":
            try:
                pin = backups.certificate(h)
                return dict(pin=pin, match=pin == b["backup_pin"] if b.get("backup_pin") else None)
            except OSError:
                raise Stop("TR-064 über HTTPS auf Port 49443 nicht erreichbar.") from None
        check(store.config()["ready"], "Sicherungskennwort in der App-Konfiguration setzen (mindestens 8 Zeichen).")
        check(action in ("backup_toggle", "backup_now"), "Unbekannte Aktion.")
        if q.get("pin"):
            check(q["pin"] == backups.certificate(h), "Zertifikat hat sich geändert.")
            b["backup_pin"] = q["pin"]
        if action == "backup_toggle":
            check(q.get("enabled") is True and h in stored, "Bitte zuerst den Box-Zugang speichern.")
        try:
            make_backup(store, b)
        except Stop as exc:
            # If only the optional copy failed, keep local automation operational.
            if (action == "backup_toggle" and b.get("backup_results", {}).get("primary") == ""
                    and b["backup_results"].get("smb")):
                b["backup_auto"] = True
                save()
                raise Stop(str(exc) + " · Automatik ist aktiv.") from None
            raise
        if action == "backup_toggle":
            b["backup_auto"] = True
            save()
    return backup_info(store, b)


def dispatch(q, report=lambda i: None):
    now = time.monotonic()
    for k in list(plans):
        if plans[k][0] < now:
            del plans[k]
    global snapshot
    action = q["action"]
    if action.startswith("backup_"):
        return backup_action(q)
    if action == "startup":
        if snapshot and now - snapshot[0] < 300:
            return dict(snapshot[1], cached=True, refresh=now - snapshot[0] >= 30)
        return status()
    if action in ("apply", "lock", "remove", "forget", "add", "status"):
        snapshot = None
    if action == "sync_report":
        return {"report": last_sync()}
    if action == "status":
        return status()
    if action == "preview":
        if q.get("op") == "cleanup":
            preview = mesh_cleanup(q)
        else:
            preview = change(q)
        token = secrets.token_urlsafe(24)
        plans[token] = (now + 90, q, preview)
        times = {p["box"]: archive().current(boxes[p["box"]]) for p in preview if p.get("method")!="SKIP"} if ha else {}
        return dict(token=token, preview=preview, backups=times)
    if action == "apply":
        item = plans.pop(q["token"], None)
        check(item, "Vorschau abgelaufen. Erneut prüfen.")
        if any(p["repeater"] and p["before"]["active"] == "1" for p in item[2]):
            check(q.get("mesh_confirm") is True, "Aktive Mesh-Verbindung nicht bestätigt.")
        if ha:
            store = archive()
            for p in item[2]:
                if p.get("method") == "SKIP":
                    continue
                check(store.current(boxes[p["box"]]) or (isinstance(q.get("waived"), list) and p["box"] in q["waived"]),
                      "Keine aktuelle Sicherung für " + p["box"] + ". Vorschau erneuern.")
        if item[1].get("op") == "cleanup":
            return mesh_cleanup(item[1], item[2])
        return change(item[1], item[2])
    h = str(ip(q["host"]))
    if action not in ("remove", "lock", "forget"):
        check(allowed(h, policy()), "Box durch IP-Freigabeliste gesperrt.")
    if action == "dns":
        check(
            h in keys and re.fullmatch("[A-Za-z0-9-]{1,63}", q["name"]),
            "DNS-Name oder Box ungültig.",
        )
        return dict(
            a=lookup(h, q["name"] + ".fritz.box"), ptr=lookup(h, str(ip(q["ip"])), True)
        )
    if action == "detail":
        b = boxes[h]
        with connect(b, keys[h]) as c:
            (r,) = [r for r in inventory(c, b) if r == q["row"]]
            d, ips = details(c, r)
            return dict(
                ipv4=ips,
                neighbor=d.get("neighbour_name"),
                mesh=d.get("mesh_UIDs"),
                wlan=d.get("wlan_UIDs"),
                manual=d.get("manu_name"),
                repeater=repeater(r, d),
                nexus=d.get("nexuspeer_UID"),
                model=d.get("modelname"),
                rules=d.get("forwardrules_UIDs"),
            )
    check(not demo, "Im Demomodus sind die Boxen vorgegeben.")
    plans.clear()
    if action == "add":
        b = dict(boxes.get(h, {}), host=h, user=q["user"].strip())
        check(q["password"], "Kennwort fehlt.")
        report(1)
        with connect(b, q["password"]) as c:
            report(2)
            loaded = (*display_inventory(c, b), operating_mode(c))
        check(
            not any(x != h and v["mac"] == b["mac"] for x, v in boxes.items()),
            "Box bereits vorhanden.",
        )
        remember = q.get("remember") is True
        b["shared"] = remember and q.get("shared") is True
        b["paused"] = False
        if remember:
            stored[h] = seal(b, q["password"])
        else:
            stored.pop(h, None)
            b["backup_auto"] = False
        boxes[h] = b
        keys[h] = q["password"]
        save()
        return status(h, report, loaded)
    elif action in ("remove", "lock", "forget") and h in boxes:
        keys.pop(h, None)
        boxes[h]["paused"] = True
        if action != "lock":
            stored.pop(h, None)
            boxes[h]["shared"] = False
            boxes[h]["backup_auto"] = False
        if action == "remove":
            boxes.pop(h, None)
            for k in list(deletions):
                if k[0] == h:
                    del deletions[k]
        save()
    else:
        raise Stop("Unbekannte Aktion.")
    return status()


@app.post("/api")
def api(q: dict):
    ticket = q.get("ticket")
    if q.get("action") == "progress":
        return {"stage": progress.get(str(ticket), 0)}
    if (
        q.get("action") == "add"
        and isinstance(ticket, str)
        and re.fullmatch("[a-f0-9]{32}", ticket)
    ):
        try:
            return handle(q, lambda stage: progress.update({ticket: stage}))
        finally:
            progress.pop(ticket, None)
    return handle(q)


progress = {}


def handle(q, report=lambda i: None):
    with lock:
        try:
            return dispatch(q, report)
        except Stop as e:
            return JSONResponse({"error": str(e)}, 400)
        except Exception:
            return JSONResponse(
                {
                    "error": "Eingabe, Box-Verbindung oder Antwortformat prüfen. Bei Schreibversuch Zustand neu laden."
                },
                400,
            )


if __name__ == "__main__":
    import uvicorn

    if ha:
        import namesync, sys
        threading.Thread(target=schedule, daemon=True).start()

        threading.Thread(
            target=namesync.listen, args=(sys.modules[__name__],), daemon=True
        ).start()

    uvicorn.run(
        app,
        host="0.0.0.0" if ha else "127.0.0.1",
        port=8099,
        proxy_headers=False,
        access_log=False,
    )
