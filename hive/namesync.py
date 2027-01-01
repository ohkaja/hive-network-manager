"""Supervisor stdin commands. Only friendly_name may be written."""

import json
import os
import re
import time
from datetime import datetime, timezone
from topology import mac_findings
from router import Stop, check, normalize


def endpoint(core, options, value):
    if not value.startswith("mac/"):
        return str(core.ip(value))
    mac = value[4:].upper().replace("-", ":")
    check(core.goodmac(mac), "Keine eindeutige Geräte-MAC. IPv4 im Blueprint verwenden.")
    entries = {h: b["mac"].upper() for h, b in core.boxes.items()
               if b.get("shared") and not b.get("paused")}
    for b in options.get("accounts", []):
        entries[b["host"]] = b["mac"].strip().upper()
    hits = [h for h, m in entries.items() if m == mac]
    check(len(hits) == 1, "HA-Gerät keiner eindeutigen freigegebenen Box zugeordnet. IPv4 verwenden.")
    return str(core.ip(hits[0]))


def run(core, options, command, report):
    check(
        isinstance(command, dict) and command.get("command") == "sync_names",
        "Unbekannter Befehl.",
    )
    check(
        set(command) <= set("command source target mode manual_only exclude max_changes automation".split()),
        "Unbekanntes Feld im Auftrag.",
    )
    entity = command.get("automation", "")
    check(isinstance(entity, str) and (not entity or re.fullmatch(r"automation\.[a-z0-9_]{1,255}", entity)),
          "Ungültige Automations-ID.")
    if entity:
        report["automation"] = entity
    src, dst = command.get("source"), command.get("target")
    mode = command.get("mode", "preview")
    manual = command.get("manual_only", True)
    exclude = command.get("exclude", [])
    check(
        mode in ("preview", "apply") and type(manual) is bool,
        "Modus oder manual_only ungültig.",
    )
    check(
        isinstance(exclude, list)
        and all(isinstance(m, str) and core.goodmac(m) for m in exclude),
        "Ausschlussliste ungültig.",
    )
    check(
        isinstance(src, str) and isinstance(dst, str) and src != dst,
        "Zwei unterschiedliche IP-Adressen erforderlich.",
    )
    report.update(mode=mode)
    src, dst = (endpoint(core, options, v) for v in (src, dst))
    check(src != dst, "Quelle und Ziel sind identisch.")
    report.update(source=src, target=dst, mode=mode, manual_only=manual)
    check(all(core.allowed(h, options) for h in (src, dst)), "Box durch IP-Freigabeliste gesperrt.")
    directions = (options.get("allowed_directions") or "").strip()
    if directions:
        pairs = [[s.strip() for s in pair.split(">")] for pair in directions.split(",")]
        check([src, dst] in pairs, "Richtung nicht freigegeben.")
    if mode == "apply":
        check(not options.get("read_only"), "Nur-Lese-Modus aktiv.")
        check(options.get("allow_auto_apply") is True, "Automatisches Schreiben in der App nicht freigegeben.")
    fixed = options.get("fixed_source")
    check(not fixed or fixed == src, "Andere Quellbox gesperrt. Feste Quelle in den App-Optionen prüfen.")
    accounts = {}
    for entry in options.get("accounts", []):
        host = str(core.ip(entry["host"]))
        mac = entry["mac"].upper().strip()
        check(
            core.goodmac(mac)
            and host not in accounts
            and entry["user"].strip()
            and entry["password"],
            "App-Zugänge prüfen.",
        )
        check(all(mac != b["mac"] for b in accounts.values()), "Doppelte Box-MAC.")
        accounts[host] = dict(
            host=host, user=entry["user"].strip(), mac=mac, password=entry["password"]
        )
    for host in (src, dst):
        box = core.boxes.get(host)
        if host not in accounts and box and box.get("shared") and not box.get("paused"):
            check(all(box["mac"] != entry["mac"] for entry in accounts.values()),
                  "Doppelte Box-MAC bei den Automationszugängen.")
            accounts[host] = dict(box, password=core.saved_password(box))
    check(
        src in accounts and dst in accounts,
        "Quelle und Ziel in den App-Zugängen hinterlegen.",
    )
    protected = (
        {b["mac"] for b in accounts.values()}
        | {m.upper() for m in exclude}
        | {b["mac"] for b in core.boxes.values()}
    )
    limit = options.get("max_changes", 10)
    check(type(limit) is int and 1 <= limit <= 100, "Änderungslimit ungültig.")
    requested = command.get("max_changes", limit)
    if type(requested) is float and requested.is_integer():
        requested = int(requested)
    check(type(requested) is int and 1 <= requested <= 100, "Blueprint-Limit ungültig.")
    report["limit"] = limit = min(limit, requested)
    s, t = accounts[src], accounts[dst]
    changes = report["changes"]
    rejected = report["skipped"]

    def candidate(c, box, rows, row, source):
        mac = row["mac"].upper()
        check(
            core.goodmac(mac) and core.macs(row) == {mac},
            "Mehrere MACs oder ungültige MAC.",
        )
        check(sum(mac in core.macs(x) for x in rows) == 1, "MAC mehrfach zugeordnet.")
        check(
            row["ip"] not in accounts and row["ip"] not in core.boxes, "Box geschützt."
        )
        check(
            row["ip"] and sum(x["ip"] == row["ip"] for x in rows) == 1,
            "IP nicht eindeutig.",
        )
        d, ips = core.details(c, row)
        check(set(ips) == {row["ip"]}, "Weitere oder fehlende IPv4-Adresse.")
        check(
            "nexuspeer_UID" in d
            and not d["nexuspeer_UID"]
            and not core.repeater(row, d)
            and "fritz!" not in (str(d.get("modelname", "")) + row["name"]).lower(),
            "Mesh- oder Infrastrukturprofil.",
        )
        if source:
            check(
                not manual or str(d.get("manu_name")) == "1",
                "Quellname nicht manuell vergeben.",
            )
        else:
            check(
                "friendly_name_editable" in d.get("modification_flags", "").split(","),
                "Name gesperrt.",
            )
        return d

    def validate(a, b, x, y, new):
        check(x["ip"] == y["ip"] and x["ip"], "IP-Abweichung oder fehlende IP.")
        check(
            re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", new)
            and not re.fullmatch(r"(?:PC-.*|[0-9A-F]{12,})", new, re.I),
            "Platzhalter oder ungültiger Name.",
        )
        for rows, r in [(a, x), (b, y)]:
            check(
                not any(
                    new.lower() in (p["friendly_name"].lower(), p["name"].lower())
                    for p in rows
                    if p != r
                ),
                "Namenskonflikt.",
            )
        candidate(sc, s, a, x, True)
        candidate(tc, t, b, y, False)

    with (
        core.connect(s, s.pop("password")) as sc,
        core.connect(t, t.pop("password")) as tc,
    ):
        a, b = core.inventory(sc, s), core.inventory(tc, t)
        # Compare reciprocal, uncontested repeater identities only for reporting.
        left, right = dict(name=s["host"], rows=a), dict(name=t["host"], rows=b)
        mac_findings([left, right])
        merged = left["repeater_groups"]
        report["checked"] = 0
        jobs = []
        for x in a:
            mac = x["mac"].upper()
            if mac in protected or x.get("vpn"):
                continue
            hits = [y for y in b if mac and mac == y["mac"].upper()]
            group = merged.get(x["UID"])
            if group:
                hits = [y for y in b if right["repeater_groups"].get(y["UID"]) == group]
            if any(y.get("vpn") for y in hits):
                continue
            report["checked"] += 1
            new = x["friendly_name"] or x["name"]
            profile = dict(mac=mac, name=new, ip=x["ip"])
            if len(hits) != 1:
                reason = ("Haupt-MAC fehlt." if not mac else
                          "Mehrere Zielprofile mit dieser MAC." if hits else
                          "Kein Zielprofil mit dieser Haupt-MAC.")
                rejected.append(dict(profile, reason=reason))
                continue
            y = hits[0]
            old = y["friendly_name"] or y["name"]
            if new == old:
                report["same"] += 1
                continue
            if group:
                rejected.append(dict(profile, reason="Zusammengehörige Repeater-Schnittstellen. Kein automatisches Umbenennen."))
                continue
            try:
                validate(a, b, x, y, new)
            except Stop as e:
                rejected.append(dict(profile, reason=str(e)))
                continue
            item = dict(mac=mac, old=old, new=new, ip=x["ip"], state="Geplant")
            changes.append(item)
            jobs.append((x, y, item))
        if mode == "preview":
            return
        check(len(jobs) <= limit, "Änderungslimit überschritten. Nichts geschrieben.")
        for x, y, item in jobs:
            a, b = core.inventory(sc, s), core.inventory(tc, t)
            check(x in a and y in b, "Profil zwischenzeitlich geändert. Abbruch.")
            validate(a, b, x, y, item["new"])
            with (core.folder / "journal.jsonl").open("a", encoding="utf8") as f:
                f.write(
                    json.dumps(
                        dict(
                            time=time.time(),
                            source=src,
                            target=dst,
                            before=y,
                            new=item["new"],
                        )
                    )
                    + "\n"
                )
            item["state"] = "Status offen"
            tc.rest(y["UID"], "PUT", {"friendly_name": item["new"]})
            after = normalize(tc.rest(y["UID"]))
            check(
                all(
                    after[k] == y[k]
                    for k in ("UID", "mac", "maclist", "ip", "static_dhcp")
                )
                and after["friendly_name"] == item["new"],
                "Zielwerte nicht bestätigt. Kein weiterer Versuch.",
            )
            item["state"] = "Bestätigt"


def process(core, command):
    report = dict(
        time=datetime.now(timezone.utc).isoformat(),
        same=0,
        changes=[],
        skipped=[],
        error="",
    )
    with core.lock:
        core.snapshot = None
        try:
            options = json.loads(
                (core.folder / "options.json").read_text(encoding="utf8")
            )
            run(core, options, command, report)
        except Stop as e:
            report["error"] = str(e)
        except Exception:
            report["error"] = "Abbruch. Zugang, Box-Verbindung und Profilformat prüfen."
        confirmed = sum(x["state"] == "Bestätigt" for x in report["changes"])
        print(
            "HIF!E Manager",
            report.get("mode", ""),
            "geplant",
            len(report["changes"]),
            "bestätigt",
            confirmed,
            "übersprungen",
            len(report["skipped"]),
            report["error"],
            flush=True,
        )
        tmp = core.folder / "sync.tmp"
        tmp.write_text(json.dumps(report), encoding="utf8")
        tmp.replace(core.folder / "sync.json")
    return report


def listen(core):
    decoder = json.JSONDecoder()
    pending = b""
    while chunk := os.read(0, 8192):
        pending += chunk
        while pending.strip():
            pending = pending.lstrip()
            try:
                raw = pending.decode("utf8")
                cmd, end = decoder.raw_decode(raw)
            except (UnicodeDecodeError, ValueError):
                if len(pending) > 65536:
                    pending = b""
                break
            pending = raw[end:].encode("utf8")
            try:
                process(core, cmd)
            except Exception:
                print("HIF!E Manager konnte den Auftrag nicht protokollieren.", flush=True)
