"""Reduce FRITZ mesh responses before exposing them to the UI."""

from collections import defaultdict
from roles import mac
import re


def key(v):
    m = mac(v)
    return m if re.fullmatch("[0-9A-F]{12}", m) and int(m, 16) else ""


def short(raw):
    nodes = raw.get("nodes", []) if isinstance(raw, dict) else raw
    out = []
    seen = set()
    edges = []
    ports = {}
    for n in nodes:
        uid = n.get("uid")
        if not uid:
            continue
        aliases = n.get("device_mac_address_aliases") or []
        if isinstance(aliases, str):
            aliases = aliases.split(",")
        addresses = [
            str(a.get("value", "")).split("/")[0]
            for a in n.get("ip_addresses") or []
            if isinstance(a, dict)
            and a.get("version") == "V4"
            and "LINK_LOCAL" not in (a.get("attributes") or [])
        ]
        out.append(
            dict(
                id=uid,
                wlan_sources=sorted({key(p["source"].get("value")) for p in n.get("node_interfaces") or []
                                     if isinstance(p, dict) and p.get("type") == "WLAN"
                                     and isinstance(p.get("source"), dict)
                                     and p["source"].get("type") == "NEXUS TYPE"} - {""}),
                mac=key(n.get("device_mac_address")),
                interfaces=sorted({key(p.get("mac_address")) for p in n.get("node_interfaces") or []
                                   if isinstance(p, dict)} - {""}),
                aliases=sorted({key(m) for m in aliases} - {""}),
                name=n.get("device_friendly_name") or n.get("device_name") or "",
                model=n.get("device_model") or "",
                ip=next(iter(addresses), ""),
                role=n.get("mesh_role") if n.get("is_meshed") else "",
            )
        )
        for p in n.get("node_interfaces") or []:
            links = [
                l for l in p.get("node_links") or [] if l.get("state") == "CONNECTED"
            ]
            ports[p.get("uid")] = (p.get("name") or "", len(links))
            for l in links:
                k = (
                    l.get("node_interface_1_uid"),
                    l.get("node_interface_2_uid"),
                    l.get("uid"),
                )
                if k not in seen:
                    seen.add(k)
                    edges.append(l)
    links = []
    for l in edges:
        a, b = [ports.get(l.get(f"node_interface_{i}_uid"), ("", 0)) for i in [1, 2]]
        wifi = l.get("type") == "WLAN"
        band = next(
            (
                v
                for k, v in [("2G", "2,4 GHz"), ("5G", "5 GHz"), ("6G", "6 GHz")]
                if k in (a[0] + b[0])
            ),
            "",
        )

        def rate(k):
            v = l.get("cur_data_rate_" + k)
            return (
                round(v / 1000, 1)
                if isinstance(v, (int, float)) and 0 < v < 100000000
                else None
            )

        signal = l.get("rx_rcpi")
        links.append(
            dict(
                a=l.get("node_1_uid"),
                b=l.get("node_2_uid"),
                ports=[a[0], b[0]],
                kind=l.get("type") or "?",
                band=band if wifi else "",
                rx=rate("rx"),
                tx=rate("tx"),
                signal=signal
                if wifi and isinstance(signal, (int, float)) and -125 <= signal < 0
                else None,
                uncertain=not wifi
                and (not l.get("learned_via_lldp") or max(a[1], b[1]) > 1),
                shared=not wifi and max(a[1], b[1]) > 1,
            )
        )
    return dict(nodes=out, links=links)


def forest(boxes, only=None):
    sources = [b for b in boxes if not b["locked"] and (not only or b["host"] == only)]
    sources.sort(key=lambda b: b.get("mesh") != "Mesh-Master")
    nodes = {}
    ids = {}
    index = defaultdict(set)
    edges = defaultdict(list)
    diagnostics = {(b["host"], uid) for b in sources
                   for uid, obs in b.get("observations", {}).items() if obs["diagnostic"]}
    preferred = set()
    router_ips = set()

    def create(k, n):
        nodes[k] = dict(
            id=k,
            name=n.get("name") or "",
            mac=n.get("mac", ""),
            ip=n.get("ip", ""),
            model=n.get("model", ""),
            role=n.get("role", ""),
            profiles=[],
            flags=[],
            children=[],
            extra=[],
            active=False,
            badges=[],
        )

    for box in sources:
        host = box["host"]
        used = set()
        for n in box.get("_graph", {}).get("nodes", []):
            ms = set(n["aliases"] + [n["mac"]]) - {""}
            match = set().union(*(index[m] for m in ms))
            k = next(iter(match)) if len(match) == 1 else None
            if k is None or k in used:
                k = len(nodes)
                create(k, n)
                if match:
                    nodes[k]["flags"].append("MAC-Zuordnung unklar")
            used.add(k)
            for m in ms:
                index[m].add(k)
            ids[host, n["id"]] = k
        for e in box.get("_graph", {}).get("links", []):
            a, b = ids.get((host, e["a"])), ids.get((host, e["b"]))
            if a is None or b is None or a == b:
                continue
            score = (
                60
                if e["kind"] == "WLAN"
                else 5
                if e["shared"]
                else 20
                if e["uncertain"]
                else 50
            ) + (10 if box.get("mesh") == "Mesh-Master" else 0)
            edges[tuple(sorted([a, b]))].append(
                (score, dict(e, a=a, b=b, source=box["name"]))
            )
    for box in sources:
        for r in box["rows"]:
            m = key(r["mac"])
            candidates = index[m] if m else set()
            if len(candidates) == 1:
                k = next(iter(candidates))
            else:
                k = len(nodes)
                create(k, dict(mac=m))
                if m and not candidates:
                    index[m].add(k)
                else:
                    nodes[k]["flags"].append("MAC-Zuordnung unklar")
            x = nodes[k]
            label = r["friendly_name"] or r["name"]
            secondary = (box["host"], r["UID"]) in diagnostics
            if not secondary:
                if label and k not in preferred:
                    x["name"] = label
                    preferred.add(k)
                if r["ip"] and (box.get("dhcp") or k not in router_ips):
                    x["ip"] = r["ip"]
                    router_ips.add(k)
            elif not x["name"]:
                x["name"] = label
            x["profiles"].append([box["host"], r["UID"], label, r["ip"]])
            x["active"] |= not secondary and r["active"] == "1"
    roots = []
    for box in boxes:
        hits = index[key(box["mac"])]
        if len(hits) != 1:
            continue
        k = next(iter(hits))
        x = nodes[k]
        if box["locked"]:
            continue
        if box.get("mesh") == "Mesh-Master":
            x["badges"].append("Master")
        if box.get("dhcp"):
            x["badges"].append("DHCP")
        if box.get("dns"):
            x["badges"].append("DNS")
        if box in sources:
            roots.append(k)
    parents = list(nodes)

    def root(k):
        while parents[k] != k:
            parents[k] = parents[parents[k]]
            k = parents[k]
        return k

    adj = defaultdict(list)
    for (a, b), links in sorted(
        edges.items(), key=lambda z: max(s for s, _ in z[1]), reverse=True
    ):
        links.sort(key=lambda z: -z[0])
        e = links[0][1]
        for k in (a, b):
            nodes[k]["active"] = True
        if root(a) != root(b):
            parents[root(a)] = root(b)
            adj[a].append((b, e))
            adj[b].append((a, e))
            links = links[1:]
        for _, other in links:
            for k in (a, b):
                nodes[k]["extra"].append(other)
    for x in nodes.values():
        for i, msg in [(2, "Namensabweichung"), (3, "IP-Abweichung")]:
            if len({p[i].lower() for p in x["profiles"] if p[i] and (p[0], p[1]) not in diagnostics}) > 1:
                x["flags"].append(msg)
        if x["role"] == "master" and "Master" not in x["badges"]:
            x["badges"].append("Master")
        if x["role"] == "slave":
            x["badges"].append("Mesh")
        if not x["name"]:
            x["name"] = x["model"] or x["ip"] or x["mac"] or "Unbekannt"
    visited = set()
    trees = []
    loose = []
    for k in sorted(roots, key=lambda i: "Master" not in nodes[i]["badges"]) + list(
        nodes
    ):
        if k in visited:
            continue
        (trees if adj[k] or k in roots else loose).append(k)
        visited.add(k)
        todo = [k]
        while todo:
            u = todo.pop()
            for v, e in sorted(
                adj[u], key=lambda t: (-len(adj[t[0]]), nodes[t[0]]["name"].lower())
            ):
                if v in visited:
                    continue
                nodes[u]["children"].append(v)
                nodes[v]["edge"] = e
                todo.append(v)
                visited.add(v)
    return dict(nodes=list(nodes.values()), trees=trees, loose=loose)


def repeater_identity(row):
    """Only explicit reciprocal lists qualify for the offline fallback."""
    label = (row["friendly_name"] or row["name"]).strip().casefold()
    if not row["ip"] or not re.search(r"(?:^|[- ])rpt[-_ ]?\d+|repeater", label):
        return None
    primary = key(row["mac"])
    members = frozenset(key(m) for m in row["maclist"].split(","))
    if (not primary or primary not in members or len(members) < 2 or "" in members
            or any(int(m[:2], 16) & 1 for m in members)):
        return None
    return row["ip"], label, members


def mac_findings(items):
    """Compare reported addresses without changing rows used for write verification."""
    profiles = []
    owners = defaultdict(list)
    by_main = defaultdict(list)
    mesh = defaultdict(set)
    for box in items:
        box["mac_notes"] = {}
        box["repeater_groups"] = {}
        box["mesh_peers"] = defaultdict(list)
        if box.get("locked"):
            continue
        for node in box.get("_graph", {}).get("nodes", []):
            if node.get("role") not in ("master", "slave", "repeater") and not re.search(
                r"fritz!(?:box|repeater|wlan)", node.get("model", ""), re.I
            ):
                continue
            members = frozenset(filter(None, (key(m) for m in [
                node["mac"], *node["aliases"], *node.get("interfaces", [])
            ])))
            for addr in members:
                mesh[addr].add(members)
        for row in box["rows"]:
            if box.get("observations", {}).get(row["UID"], {}).get("diagnostic"):
                continue
            primary = key(row["mac"])
            listed = {key(v) for v in row["maclist"].split(",")} - {""}
            addresses = listed | ({primary} if primary else set())
            i = len(profiles)
            profiles.append((box, row, primary, addresses))
            if primary:
                by_main[primary].append(i)
            for addr in addresses:
                owners[addr].append(i)

    def fmt(addr):
        return ":".join(addr[j:j+2] for j in range(0, 12, 2))

    def note(i, title, description, kind="alias"):
        box, row, _, _ = profiles[i]
        box["mac_notes"].setdefault(row["UID"], []).append([title, description, kind])

    def label(i):
        b, r, primary, _ = profiles[i]
        device = r["friendly_name"] or r["name"] or r["UID"]
        return f'{b["name"]} / {device} ({r["ip"] or "ohne IP"}, {r["UID"]}, Haupt-MAC {fmt(primary) or "fehlt"})'

    # Group only a complete, uncontested identity across distinct boxes.
    candidates = defaultdict(set)
    merged = {}
    for i, (_, row, _, _) in enumerate(profiles):
        signature = repeater_identity(row)
        if signature:
            candidates[signature].add(i)
    for (ip, _, members), ids in candidates.items():
        mains = {profiles[i][2] for i in ids}
        if len(mains) < 2 or len({id(profiles[i][0]) for i in ids}) != len(ids):
            continue
        if any(set(owners[m]) != ids for m in members):
            continue
        if any(r["ip"] == ip and i not in ids for i, (_, r, _, _) in enumerate(profiles)):
            continue
        if any(not mains <= node for m in mains for node in mesh[m]):
            continue
        for i in ids:
            box, row, primary, _ = profiles[i]
            merged[i] = min(mains)
            box["repeater_groups"][row["UID"]] = merged[i]
            box["mesh_peers"][row["UID"]] = sorted(mains - {primary})
            note(i, "Mehrere Schnittstellen desselben Repeaters",
                 "IP, Name und MAC-Listen stimmen überein. Die Boxen verwenden verschiedene Haupt-MACs. Beide Profile bleiben erhalten.", "mesh")

    # Also match disjoint interface lists when a mesh node identifies both.
    def interfaces(i, j):
        b, x, m, a = profiles[i]
        c, y, n, d = profiles[j]
        if i != j and i in merged and merged[i] == merged.get(j):
            return True
        return (b is not c and m and n and m != n and x["ip"] and x["ip"] == y["ip"]
                and any(a | d <= node for node in mesh.get(m, ()))
                and all(all(m in node and n in node for node in mesh[k]) for k in (m, n))
                and all(sum(k in profiles[p][3] and profiles[p][0] is side for p in owners[k]) <= 1
                        for k in (m, n) for side in (b, c)))

    for i, (box, row, primary, addresses) in enumerate(profiles):
        if mesh.get(primary):
            for j, (_, _, n, _) in enumerate(profiles):
                if interfaces(i, j) and n not in box["mesh_peers"][row["UID"]]:
                    box["mesh_peers"][row["UID"]].append(n)
        if not primary:
            note(i, "Haupt-MAC fehlt oder ist ungültig", "Keine eindeutige Zuordnung möglich.")
        peers = by_main.get(primary, [])
        confirmed = primary and any(addresses <= node for node in mesh.get(primary, ()))
        if i in merged:
            continue
        if confirmed and (len(addresses) > 1 or any(len(n) > 1 for n in mesh[primary])):
            note(i, "Mesh-Schnittstellen", "Bei WLAN-Repeatern können die Boxen unterschiedliche MAC-Adressen für 2,4 und 5 GHz melden. Die Adressen gehören laut Mesh zum selben Gerät. Kein Handlungsbedarf für diese Schnittstellen.", "mesh")
        if len(peers) > 1:
            common = set.intersection(*(profiles[j][3] for j in peers))
            extra = addresses - common
            if extra and not confirmed:
                note(i, "Abweichende MAC-Liste", "Nicht auf allen Boxen gemeldet: " +
                     ", ".join(map(fmt, sorted(extra))) + ". Schnittstellen vergleichen.")
        elif len(addresses) > 1 and not mesh.get(primary):
            note(i, "Weitere MAC-Adressen", "Nur eine Box meldet dieses Profil. "
                 "Schnittstellen und mögliche gemeinsame Profile prüfen.")

        # A device name containing a hardware ID can expose an otherwise hidden
        # merged profile. A name alone is not sufficient proof of a conflict.
        match = re.fullmatch(r"shelly[\w-]*-([0-9a-f]{12})", row["name"], re.I)
        if match and primary and key(match[1]) and key(match[1]) != primary:
            note(i, "Shelly-Kennung weicht ab",
                 f'Name enthält {fmt(key(match[1]))}, Haupt-MAC ist {fmt(primary)}. Geräteprofil prüfen.')

        collisions = defaultdict(list)
        for addr in addresses:
            for j in owners[addr]:
                if j == i:
                    continue
                other_box, other_row, other_main, other_addresses = profiles[j]
                if box is not other_box:
                    if primary and primary == other_main:
                        continue
                    if interfaces(i, j):
                        continue
                collisions[j].append(addr)
        for j, shared in collisions.items():
            shared_text = ", ".join(map(fmt, sorted(shared)))
            note(i, "MAC mehrfach zugeordnet",
                 f"{shared_text} bei {label(i)} und {label(j)}. Profile vor Änderungen vergleichen.", "mac")


def fritz_models(items):
    candidates = defaultdict(dict)

    def add(address, model):
        address = key(address)
        model = " ".join(str(model or "").split())
        if address and re.match(r"^FRITZ!?(?:Box|Repeater|WLAN|Powerline|Smart|DECT|Fon|Mesh)\b.*\d", model, re.I):
            candidates[address][model.casefold()] = model

    for b in items:
        if b.get("locked") or b.get("error"):
            continue
        add(b.get("mac"), b.get("model"))
        for r in b.get("rows", []):
            add(r["mac"], b.get("profile_models", {}).get(r["UID"]))
        for n in b.get("_graph", {}).get("nodes", []):
            for address in [n["mac"], *n.get("interfaces", [])]:
                add(address, n.get("model"))
    return {addr: list(values.values()) for addr, values in candidates.items()}


def observations(items):
    """Keep local observations separate from the exact records used for writes."""
    for b in items:
        b["observations"] = {}
        if b.get("locked") or b.get("error"):
            continue
        graph = b.get("_graph", {})
        nodes = {n["id"]: n for n in graph.get("nodes", [])}
        connected = defaultdict(set)
        for link in graph.get("links", []):
            for a, other in (("a", "b"), ("b", "a")):
                peer = nodes.get(link[other], {})
                medium = link["kind"]
                label = peer.get("name") or peer.get("model") or ""
                if medium == "WLAN" or b.get("mesh") == "Mesh-Master":
                    connected[link[a]].add(" · ".join(filter(None, (medium, link.get("band"), label))))
        by_mac = defaultdict(list)
        for n in nodes.values():
            if n["mac"]:
                by_mac[n["mac"]].append(n)
        client = b.get("mesh") == "Mesh-Mitglied" and b.get("operating_mode") in ("IP-Client", "Bridge")
        for r in b.get("rows", []):
            hits = by_mac.get(key(r["mac"]), [])
            node = hits[0] if len(hits) == 1 else {}
            diagnostic = (r.get("compact") or (client and b.get("dhcp") is not True))
            b["observations"][r["UID"]] = dict(
                diagnostic=bool(diagnostic and not r.get("vpn") and r.get("static_dhcp") != "1"),
                ip=node.get("ip", ""),
                links=sorted(connected.get(node.get("id"), set())),
            )


def views(items):
    observations(items)
    mac_findings(items)
    for box in items:
        nodes = box.get("_graph", {}).get("nodes", [])
        names = {n["mac"]:n["name"] for n in nodes if n.get("mac") and n.get("name") and n.get("role")}
        box["wlan_sources"] = {n["mac"]: [names.get(m, m) for m in n["wlan_sources"]]
                               for n in nodes if n.get("mac") and n.get("wlan_sources")}
    result = {
        k: forest(items, k or None)
        for k in [""] + [b["host"] for b in items if not b["locked"]]
    }
    for b in items:
        b["hasGraph"] = bool(b.get("_graph", {}).get("nodes"))
        b.pop("_graph", None)
    return result
