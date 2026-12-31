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
                mac=key(n.get("device_mac_address")),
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
            if not x["profiles"] or not x["name"]:
                x["name"] = label or x["name"]
            if r["ip"] and (not x["ip"] or not x["profiles"]):
                x["ip"] = r["ip"]
            x["profiles"].append([box["host"], r["UID"], label, r["ip"]])
            x["active"] |= r["active"] == "1"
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
            if len({p[i].lower() for p in x["profiles"] if p[i]}) > 1:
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


def views(items):
    result = {
        k: forest(items, k or None)
        for k in [""] + [b["host"] for b in items if not b["locked"]]
    }
    for b in items:
        b["hasGraph"] = bool(b.get("_graph", {}).get("nodes"))
        b.pop("_graph", None)
    return result
