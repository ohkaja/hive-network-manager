"""One MAC at a time. Never use historical addresses as deletion keys."""
from contextlib import ExitStack
import re
import secrets
import json

from router import check, Stop
from roles import mac


def match(core, rows, addr):
    hits = [r for r in rows if addr in core.macs(r)]
    if not hits:
        return None
    r = hits[0]
    check(len(hits) == 1 and core.macs(r) == {addr} and r["mac"].upper() == addr,
          "MAC nicht eindeutig oder nur als Alias vorhanden.")
    check(not r.get("vpn") and r["active"] == "0", "Gerät aktiv, VPN oder Status unklar.")
    check(r["static_dhcp"] == "0" or r.get("compact"), "DHCP-Reservierung oder DHCP-Status unklar.")
    check(re.fullmatch(r"landevice[0-9]+", r["UID"]), "Profil-ID unklar.")
    check(r["ip"] not in core.boxes and not re.search(
        r"fritz!|(?:^|[- ])rpt[-_ ]?\d+|repeater", r["name"]+" "+r["friendly_name"], re.I),
          "Infrastruktur geschützt.")
    return r


def inspect(core, c, b, row, rows, meta):
    addr = row["mac"].upper()
    d, ips = core.details(c, row)
    check(not d.get("nexuspeer_UID") and not core.repeater(row, d)
          and not re.search("fritz!", str(d.get("modelname", "")), re.I)
          and not set(ips).intersection(core.boxes), "Infrastruktur geschützt.")
    wlan = d.get("wlan_UIDs", "")
    if isinstance(wlan, list):
        wlan = ",".join(wlan)
    check(not wlan or wlan.upper() == "WLAN"+addr, "WLAN-Verweis nicht eindeutig.")
    check(str(d.get("online", "0")) == "0" and not d.get("link_list"),
          "Verbindungsstatus prüfen.")
    check(not d.get("plc_UIDs") and not d.get("parentuid"), "Weitere Geräteverknüpfungen.")
    flags = str(d.get("modification_flags", "")).split(",")
    check(str(d.get("deleteable")) in ("1", "2", "4") and
          {"device_deleteable", "device_deleteable_with_config_change"}.intersection(flags),
          "Keine Löschfreigabe durch die Firmware.")
    dedicated = bool(re.search(r"FRITZ!\s*(?:WLAN\s*)?Repeater", meta["model"], re.I))
    if row.get("compact"):
        check(dedicated and meta["dhcp"] is not True and wlan and not d.get("mesh_UIDs"),
              "Kein eindeutiges WLAN-Profil auf einem eigenständigen Repeater.")
        check(str(d.get("static_dhcp", "")) in ("", "0"), "Reservierung prüfen.")
    else:
        check(row["static_dhcp"] == "0", "Reservierung geschützt.")
    for key in ("blocked", "myfritz_enabled", "igd_fw_cnt_pcp", "igd_fw_cnt_upnp",
                "allow_pcp_and_upnp", "manu_name"):
        check(str(d.get(key, "0" if row.get("compact") else None)) == "0",
              "Manueller Name, Schutz oder unbekannter Wert bei "+key)
    for key in ("forwardrules_UIDs", "ipv6firewallrules_UIDs", "user_UIDs"):
        check(d.get(key, "" if row.get("compact") else None) in ("", []),
              "Freigabe oder unbekannter Wert bei "+key)
    check(not row["ip"] or not any(x != row and x["ip"] == row["ip"] for x in rows),
          "IP mehrfach belegt.")
    return dict(box=b["host"], identity=b.get("mac"), before=row, ipv4=ips, method="DELETE", repeater=False,
                master=meta["master"], links=dict(wlan_UIDs=wlan, mesh_UIDs=d.get("mesh_UIDs"),
                deleteable=d.get("deleteable"), modification_flags=flags))


def run(core, req, expect):
    settings = core.policy()
    check(not settings.get("read_only"), "Nur-Lese-Modus aktiv.")
    addr = req["mac"]
    check(core.goodmac(addr) and addr == addr.upper(), "Ungültige Haupt-MAC.")
    check(core.boxes and all(h in core.keys and core.allowed(h, settings)
          for h in core.boxes), "Alle eingerichteten Boxen verbinden und freigeben.")
    check(all(b["mac"].upper() != addr for b in core.boxes.values()), "Verwaltete Box geschützt.")
    state = core.status()
    check(all(not b["locked"] and not b.get("error") for b in state["boxes"]),
          "Mindestens eine Box konnte nicht gelesen werden.")
    masters = [b["host"] for b in state["boxes"] if b["mesh"] == "Mesh-Master"]
    check(len(masters) == 1, "Genau ein bestätigter Mesh-Master erforderlich.")
    check(mac(addr) not in state["models"], "FRITZ!-Gerät geschützt.")
    ids = {(b["host"], r["UID"]) for b in state["boxes"] for r in b["rows"] if mac(r["mac"]) == mac(addr)}
    for node in state["maps"][""]["nodes"]:
        if node["mac"] == mac(addr) or any((p[0], p[1]) in ids for p in node["profiles"]):
            check(not node["active"] and not node["role"] and not node["badges"],
                  "Aktive Mesh-Verbindung oder Infrastruktur erkannt.")
    targets = {t["box"]: t["row"] for t in req["targets"]}
    check(targets and targets.keys() <= core.boxes.keys(), "Ungültige Boxauswahl.")
    jobs, sessions, result = [], {}, []
    with ExitStack() as stack:
        for item in state["boxes"]:
            h = item["host"]
            b = core.boxes[h]
            models = state["models"].get(mac(b["mac"]), [])
            meta = dict(master=h in masters, dhcp=item["dhcp"],
                        model=item.get("model") or (models[0] if len(models)==1 else ""))
            try:
                c = sessions[h] = stack.enter_context(core.connect(b, core.keys[h]))
                rows = core.inventory(c, b)
                row = match(core, rows, addr)
                check(row == targets.get(h), "Zuordnung geändert. Bitte aktualisieren.")
                if not row:
                    continue
                try:
                    plan = inspect(core, c, b, row, rows, meta)
                except (Stop, ValueError, KeyError, TypeError) as exc:
                    reason = str(exc) if isinstance(exc, Stop) else "Profilformat nicht unterstützt."
                    plan = dict(box=h, before=row, method="SKIP", repeater=False, master=meta["master"],
                                links={}, ipv4=[], reason=reason)
                plan["identity"] = b["mac"]
                jobs.append((plan, meta))
            except Exception as exc:
                raise Stop(h+" · "+(str(exc) if isinstance(exc, Stop) else "Live-Prüfung fehlgeschlagen.")) from None
        jobs.sort(key=lambda j: (j[0]["master"], not j[0]["links"].get("wlan_UIDs")))
        result = [p for p, _ in jobs]
        if expect is None:
            return result
        check(expect == result, "Zustand geändert. Vorschau erneuern.")
        check(any(p["method"] == "DELETE" for p in result), "Keine löschbaren Profile.")
        if not core.demo:
            with (core.folder / ("cleanup-"+secrets.token_hex(12)+".json")).open("x", encoding="utf8") as f:
                json.dump(result, f)
        done = set()
        messages = [p["box"]+" · Ausgelassen · "+p["reason"] for p in result if p["method"]=="SKIP"]
        for p, meta in jobs:
            if p["method"] == "SKIP":
                continue
            h = p["box"]
            try:
                for host in sorted(sessions, key=lambda ip: ip == h):
                    c = sessions[host]
                    rows = core.inventory(c, core.boxes[host])
                    row = match(core, rows, addr)
                    check(row == (None if host in done else targets.get(host)),
                          host+" · Profil geändert oder erneut erkannt.")
                    if host == h:
                        check(inspect(core, c, core.boxes[h], row, rows, meta) == p, "Profil geändert.")
                c = sessions[h]
                c.rest(p["before"]["UID"], "DELETE")
                msg = core.verify_delete(c, core.boxes[h], p)
                done.add(h)
                messages.append(h+" · "+msg)
            except Exception as exc:
                messages.append(h+" · "+(str(exc) if isinstance(exc, Stop) else "Status unklar.")+" Weitere Löschungen gestoppt.")
                break
    return dict(ok=len(done)==len(result), completed=len(done), total=len(result), messages=messages)
