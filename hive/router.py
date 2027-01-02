import hashlib
import re
import xml.etree.ElementTree as ET
from contextlib import contextmanager

import httpx


class Stop(Exception):
    pass


def check(ok, message):
    if not ok:
        raise Stop(message)


fields = "UID,ip,mac,maclist,name,friendly_name,active,static_dhcp"


def normalize(row):
    check(
        isinstance(row, dict) and all(k in row for k in fields.split(",")),
        "Geräteliste unvollständig.",
    )
    result = {k: str(row[k]) for k in fields.split(",")}
    flags = row.get("flags", "")
    if isinstance(flags, str):
        flags = re.split(r"[,;\s]+", flags)
    if isinstance(flags, list) and any(str(flag).lower() == "vpn" for flag in flags):
        result["vpn"] = True
    return result


def compact_row(raw):
    check(isinstance(raw, dict) and "flags" in raw, "Unvollständiges Repeaterprofil.")
    row = normalize(dict(raw, friendly_name=raw.get("name", ""), static_dhcp=""))
    row["compact"] = True
    return row


class Router:
    def __init__(self, client):
        self.client = client
        self.sid = ""

    def request(self, method, path, **kwargs):
        response = self.client.request(method, path, **kwargs)
        check(
            response.status_code == 200,
            f"FRITZ!Box antwortet mit HTTP {response.status_code}.",
        )
        return response

    def login(self, user, password):
        path = "/login_sid.lua?version=2"
        info = ET.fromstring(self.request("GET", path).content)
        check(
            int(info.findtext("BlockTime", "0")) == 0,
            "Anmeldesperre aktiv. Bitte warten.",
        )
        challenge = info.findtext("Challenge", "")
        if challenge.startswith("2$"):
            v, n, a, m, b = challenge.split("$")
            check(
                v == "2" and 0 < int(n) <= 2000000 and 0 < int(m) <= 2000000,
                "Unbekannte Anmeldeversion.",
            )
            key = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(a), int(n))
            answer = (
                b + "$" + hashlib.pbkdf2_hmac("sha256", key, bytes.fromhex(b), int(m)).hex()
            )
        else:
            # FRITZ!OS before 7.24, only for a legacy challenge. No second login.
            check(re.fullmatch(r"[a-fA-F0-9]{8}", challenge), "Unbekannte Anmeldeversion.")
            plain = challenge + "-" + "".join(ch if ord(ch) <= 255 else "." for ch in password)
            answer = challenge + "-" + hashlib.md5(plain.encode("utf-16le")).hexdigest()
        result = ET.fromstring(
            self.request(
                "POST", path, data=dict(username=user, response=answer)
            ).content
        )
        sid = result.findtext("SID", "")
        check(
            re.fullmatch("[a-fA-F0-9]{16}", sid) and int(sid, 16),
            "Anmeldung abgelehnt. Zugang und Sperrzeit prüfen.",
        )
        self.sid = sid

    def _inventory(self, models):
        for extra in ([",modelname", ""] if models else [""]):
            try:
                raw = self._devices(fields + ",flags" + extra)
                rows = [normalize(r) for r in raw]
                if rows and all(r["static_dhcp"] in ("0", "1") for r in rows):
                    return rows, {r["UID"]:r["modelname"] for r in raw if extra and r.get("modelname")}
            except (Stop, ValueError, KeyError, TypeError):
                pass
        # Standalone repeaters expose a smaller landevice schema.
        raw = self._devices("UID,ip,mac,maclist,name,active,flags,modelname")
        return [compact_row(r) for r in raw], {r["UID"]:r["modelname"] for r in raw if r.get("modelname")}

    def display_rows(self):
        return self._inventory(True)

    def rows(self):
        return self._inventory(False)[0]

    def _devices(self, columns):
        data = self.request("GET", "/query.lua", params={
            "sid": self.sid, "devices": f"landevice:settings/landevice/list({columns})"
        }).json()
        return data["devices"]

    def create_reservation(self, body):
        # Only the collection can create a profile. Never retry a write on timeout.
        result = self.client.request(
            "POST", "/api/v0/generic/landevice/landevice",
            headers={"Authorization": "AVM-SID " + self.sid}, json=body,
        )
        check(result.status_code in (200, 201, 204),
              f"Neuanlage nicht bestätigt (HTTP {result.status_code}). "
              "Profil auf der DHCP-Box prüfen. Falls nötig das Gerät einmal verbinden.")

    def rest(self, uid, method="GET", body=None):
        check(re.fullmatch("landevice[0-9]+", uid), "Ungültige Geräte-ID.")
        path = "/api/v0/generic/landevice/landevice/" + uid
        result = self.request(
            method, path, headers={"Authorization": "AVM-SID " + self.sid}, json=body
        )
        if method == "GET":
            data = result.json()
            data = data.get("data", data)
            return data.get(uid, data)


@contextmanager
def connect(box, password):
    with httpx.Client(
        base_url="http://" + box["host"],
        timeout=8,
        trust_env=False,
        follow_redirects=False,
    ) as client:
        router = Router(client)
        router.login(box["user"], password)
        try:
            yield router
        finally:
            try:
                client.post(
                    "/login_sid.lua", data=dict(sid=router.sid, logout="1"), timeout=2
                )
            except httpx.HTTPError:
                pass
