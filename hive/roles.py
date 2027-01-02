from xml.etree import ElementTree as ET

import dns.message
import dns.query
import dns.rcode
import dns.rdatatype
import dns.reversename
import httpx

from router import check, Stop
import re
from urllib.parse import urlsplit


def lookup(host, name, ptr=False):
    key = dns.reversename.from_address(name) if ptr else name.rstrip(".") + "."
    q = dns.message.make_query(key, "PTR" if ptr else "A")
    try:
        r = dns.query.udp(q, host, timeout=1.6)
        if r.rcode() not in (0, 3) or r.flags & 512:
            return None
        return [
            v.to_text().rstrip(".")
            for rr in r.answer
            if rr.rdtype == q.question[0].rdtype
            for v in rr
        ]
    except Exception:
        return None


def soap(c, services, service, action):
    urn, path = services[service]
    check(
        path.startswith("/upnp/control/") and "?" not in path, "TR-064 Pfad ungültig."
    )
    data = f'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:{action} xmlns:u="{urn}"/></s:Body></s:Envelope>'
    res = c.post(
        path,
        content=data,
        headers={
            "Content-Type": 'text/xml; charset="utf-8"',
            "SOAPAction": f'"{urn}#{action}"',
        },
    )
    if res.status_code == 500:
        code = ET.fromstring(res.content).findtext(".//{*}errorCode", "")
        check(False, "SOAP-Fehler " + (code if code.isdigit() else "500") + ".")
    root = ET.fromstring(res.raise_for_status().content)
    return {n.tag.split("}")[-1]: n.text or "" for n in root.iter()}


def operating_mode(session):
    """Read both ctlmgr namespaces. Mesh membership is independent of routing."""
    if not getattr(session, "sid", None):
        return "Unbekannt"
    params = {"sid": session.sid}
    for namespace in ("status", "settings"):
        for field in ("opmode", "dsldmode"):
            params[namespace + field] = f"connections:{namespace}/{field}"
    params["boxmode"] = "box:settings/opmode"
    try:
        values = session.request("GET", "/query.lua", params=params).json()
        modes = {str(values.get(k, "")).lower().strip() for k in params if k != "sid"}
    except (httpx.HTTPError, Stop, ValueError, AttributeError, TypeError):
        return "Unbekannt"
    if not any(m.startswith(("dsldmode_", "opmode_")) for m in modes):
        return "Unbekannt"
    if any("ipclient" in m for m in modes):
        return "IP-Client"
    if "dsldmode_bridge" in modes:
        return "Bridge"
    if "dsldmode_router" in modes or "opmode_pppoe" in modes:
        return "Router"
    return "Unbekannt"


def qualify_dhcp(result, mode):
    result["operating_mode"] = mode
    if mode in ("IP-Client", "Bridge"):
        result["dhcp"] = False
    elif result["dhcp"] and mode != "Router":
        result["dhcp"] = None
        result["warnings"].append("DHCP konfiguriert, Routerbetrieb nicht bestätigt.")
    if result["dhcp"] is not True:
        result.update(pool="", reserved=[])
    return result


def detect(box, password, report=lambda i: None, *, mode="Unbekannt"):
    from topology import short

    report(3)
    host = box["host"]
    result = dict(
        mesh="Unbekannt",
        dhcp=None,
        dns=lookup(host, "fritz.box") or [],
        model="",
        firmware="",
        mask="",
        servers="",
        pool="",
        reserved=[],
        warnings=[],
    )
    try:
        report(4)
        with httpx.Client(
            base_url="http://" + host + ":49000",
            auth=httpx.DigestAuth(box["user"], password),
            timeout=4,
            trust_env=False,
        ) as c:
            desc = ET.fromstring(c.get("/tr64desc.xml").raise_for_status().content)
            result["model"] = desc.findtext(".//{*}modelName", "")
            services = {}
            for item in desc.findall(".//{*}service"):
                urn = item.findtext("{*}serviceType", "")
                if urn.endswith(":1"):
                    services[urn.split(":")[-2]] = (
                        urn,
                        item.findtext("{*}controlURL", ""),
                    )
            try:
                report(5)
                info = soap(c, services, "LANHostConfigManagement", "GetInfo")
                val = info["NewDHCPServerEnable"].lower()
                check(val in ("0", "1", "true", "false"), "Status fehlt")
                result.update(
                    dhcp=val in ("1", "true"),
                    mask=info.get("NewSubnetMask", ""),
                    servers=info.get("NewDNSServers", ""),
                    pool=" – ".join(
                        filter(
                            None, [info.get("NewMinAddress"), info.get("NewMaxAddress")]
                        )
                    ),
                    reserved=info.get("NewReservedAddresses", "")
                    .replace(",", " ")
                    .split(),
                )
            except Exception:
                result["warnings"].append("DHCP über TR-064 nicht ermittelbar.")
            try:
                report(6)
                step = "TR-064 Hosts"
                check("Hosts" in services, "Dienst fehlt.")
                obj = soap(c, services, "Hosts", "X_AVM-DE_GetMeshListPath")
                path = obj.get("NewX_AVM-DE_MeshListPath", "").strip()
                u = urlsplit(path)
                check(
                    (not u.netloc and not u.scheme)
                    or (u.scheme == "http" and u.netloc == host + ":49000"),
                    "Fremde Zieladresse verworfen.",
                )
                check(
                    u.path.startswith("/")
                    and not u.path.startswith("//")
                    and chr(92) not in path,
                    "Ungültiger Mesh-Pfad.",
                )
                step = "Mesh-Liste"
                reply = c.get(path, timeout=12).raise_for_status()
                raw = reply.json()
                result["_nodes"] = parse_nodes(raw)
                try:
                    result["_graph"] = short(raw)
                except (KeyError, ValueError, TypeError, AttributeError):
                    result["warnings"].append("Verbindungsdaten unvollständig.")
            except Exception as e:
                if isinstance(e, httpx.HTTPStatusError):
                    code = e.response.status_code
                    reason = f"HTTP {code}." + (
                        " Benutzerrechte prüfen." if code in (401, 403) else ""
                    )
                elif isinstance(e, httpx.TimeoutException):
                    reason = "Zeitüberschreitung."
                elif isinstance(e, Stop):
                    reason = str(e)
                elif isinstance(e, ValueError):
                    reason = "Ungültiges Antwortformat."
                else:
                    reason = "Abfrage fehlgeschlagen."
                result["warnings"].append(step + " · " + reason)
    except Exception:
        result["warnings"].append(
            "TR-064 nicht erreichbar. Zugriff für Anwendungen prüfen."
        )
    return qualify_dhcp(result, mode)


def mac(value):
    return re.sub("[-:. ]", "", str(value or "")).upper()


def parse_nodes(data):
    nodes = data.get("nodes") if isinstance(data, dict) else data
    check(isinstance(nodes, list) and nodes, "Keine Mesh-Knoten gemeldet.")
    out = []
    for n in nodes:
        if not isinstance(n, dict):
            continue
        aliases = n.get("device_mac_address_aliases") or []
        if isinstance(aliases, str):
            aliases = aliases.split(",")
        extras = {mac(a) for a in aliases}
        extras.update(
            mac(a.get("mac_address"))
            for a in n.get("node_interfaces") or []
            if isinstance(a, dict)
        )
        ips = {
            str(a.get("value")).split("/")[0]
            for a in n.get("ip_addresses") or []
            if isinstance(a, dict) and "MANAGEMENT" in (a.get("attributes") or [])
        }
        role = {
            "master": "Mesh-Master",
            "slave": "Mesh-Mitglied",
            "repeater": "Mesh-Mitglied",
        }.get(
            str(n.get("mesh_role")).lower(),
            "Kein Mesh" if n.get("is_meshed") is False else "Unbekannt",
        )
        out.append(
            (
                mac(n.get("device_mac_address")),
                extras,
                ips,
                role,
                n.get("device_firmware_version") or "",
            )
        )
    check(out, "Keine lesbaren Mesh-Knoten.")
    return out


def resolve(items):
    sources = [(b["host"], b.pop("_nodes", [])) for b in items]
    for b in items:
        if b["locked"] or b.get("mesh") != "Unbekannt":
            continue
        candidates = []
        conflict = False
        for host, nodes in sources:
            key = mac(b["mac"])
            matches = [n for n in nodes if key == n[0] or key in n[1]]
            byip = [n for n in nodes if b["host"] in n[2]]
            if len(matches) > 1 or (
                matches and byip and (len(byip) != 1 or matches != byip)
            ):
                conflict = True
                continue
            if not matches:
                continue
            n = matches[0]
            if n[3] == "Unbekannt" or (host != b["host"] and n[3] == "Kein Mesh"):
                continue
            how = "Haupt-MAC" if key == n[0] else "MAC-Alias oder Schnittstelle"
            if byip:
                how += " + Verwaltungs-IP"
            candidates.append((host != b["host"], n[3], how + " · " + host, n[4]))
        if conflict or len({v[1] for v in candidates}) > 1:
            b["warnings"].append(
                "Widersprüchliche Mesh-Daten. MAC, Verwaltungs-IP und Rollenzuordnung prüfen."
            )
        elif candidates:
            _, b["mesh"], b["mesh_source"], b["firmware"] = min(candidates)
        elif any(nodes for _, nodes in sources):
            b["warnings"].append(
                "Keine eindeutige Rolle für die MAC dieser Box in den verfügbaren Topologien."
            )
