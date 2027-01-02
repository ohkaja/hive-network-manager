from contextlib import contextmanager
from copy import deepcopy

from router import normalize

boxes = {}
keys = {}
db = {}
for i in [1, 2]:
    host = "192.168.10." + str(i)
    boxes[host] = dict(
        host=host,
        user="demo",
        name=["", "Router Keller", "Mesh Wohnung"][i],
        mac="02:00:00:10:00:0" + str(i),
    )
    keys[host] = "demo"
    db[host] = {}
    for j, (n, name, other, active, res) in enumerate(
        [
            (1, "Router Keller", "Router Keller", 1, 0),
            (2, "Mesh Wohnung", "Mesh Wohnung", 1, 0),
            (16, "Home-Assistant", "Home-Assistant", 1, 1),
            (24, "shelly-4af3", "Licht-Garten", 1, 0),
            (39, "PC-192-168-10-39", "Waschmaschine", 1, 1),
            (55, "Drucker-Buero", "Drucker-Buero", 1, 1),
            (87, "Tablet", "Tablet", 0, 0),
            (101, "Solar", "Solar", 1, 0),
            (124, "Licht-Flur", "Licht-Flur", 1, 1),
            (139, "Wetterstation", "Wetterstation", 1, 0),
            (152, "Radio", "Radio", 1, 0),
        ]
    ):
        uid = "landevice" + str(100 * i + j)
        ip = "192.168.10." + str(n)
        db[host][uid] = dict(
            UID=uid,
            name=name if i == 1 else other,
            friendly_name=name if i == 1 else other,
            mac=f"02:00:00:10:00:{j + 1:02X}",
            ip=ip,
            active=str(active),
            static_dhcp=str(res if i == 1 else 0),
            maclist="",
            iplist=[dict(entry=[dict(addrtype="IPv4", ip=ip)])],
            modification_flags="friendly_name_editable,device_deleteable",
            deleteable="1",
            **dict.fromkeys(
                [
                    "mesh_UIDs",
                    "nexuspeer_UID",
                    "forwardrules_UIDs",
                    "ipv6firewallrules_UIDs",
                    "user_UIDs",
                    "wlan_UIDs",
                ],
                "",
            ),
            **dict.fromkeys(
                [
                    "blocked",
                    "myfritz_enabled",
                    "igd_fw_cnt_pcp",
                    "igd_fw_cnt_upnp",
                    "allow_pcp_and_upnp",
                    "manu_name",
                ],
                "0",
            ),
        )


def detect(b, p, report=lambda i: None, *, mode=None):
    d = b["host"].endswith(".1")
    return dict(
        _graph=graph(b),
        model="FRITZ!Box 7590",
        firmware="154.08.55",
        mesh="Mesh-Mitglied" if d else "Mesh-Master",
        dns=[b["host"]] if d else [],
        dhcp=d,
        operating_mode="Router" if d else "IP-Client",
        mask="255.255.255.0",
        servers="192.168.10.1",
        warnings=[],
    )


def lookup(h, key, ptr=False):
    return [
        r["name"] + ".fritz.box" if ptr else r["ip"]
        for r in db[h].values()
        if (r["ip"] == key if ptr else r["name"] + ".fritz.box" == key)
    ]


@contextmanager
def connect(b, p):
    data = db[b["host"]]

    class Mock:
        def rows(self):
            return [normalize(x) for x in data.values()]

        def create_reservation(self, body):
            uid = "landevice" + str(max(int(k[9:]) for k in data) + 1)
            label = "PC-" + body["mac"].replace(":", "-")
            data[uid] = dict(UID=uid, name=label, friendly_name=label, active="0", maclist="",
                             modification_flags="friendly_name_editable,device_deleteable", deleteable="1",
                             iplist=[dict(entry=[dict(addrtype="IPv4", ip=body["ip"])])], **body)

        def rest(self, uid, method="GET", body=None):
            if method == "GET":
                return deepcopy(data[uid])
            if method == "DELETE":
                del data[uid]
            else:
                data[uid].update(body)
                if "friendly_name" in body:
                    data[uid].update(name=body["friendly_name"], manu_name="1")
                if "ip" in body:
                    data[uid]["iplist"] = [dict(entry=[dict(addrtype="IPv4", ip=body["ip"])])]

    yield Mock()


def graph(b):
    nodes = []
    links = []
    for r in db[b["host"]].values():
        j = int(r["UID"][9:]) % 100
        if j == 6 or j > 10:
            continue
        nodes.append(
            dict(
                id=j,
                mac=r["mac"].replace(":", ""),
                aliases=[],
                name=r["name"],
                model="FRITZ!Box 7590" if j < 2 else "",
                role="master" if j == 1 else "",
                ip=r["ip"],
            )
        )
    nodes.extend(
        [
            dict(
                id=11,
                mac="020000110001",
                aliases=[],
                name="Switch",
                model="Switch",
                ip="",
                role="",
            ),
            dict(
                id=12,
                mac="020000110002",
                aliases=[],
                name="Repeater Flur",
                model="FRITZ!Repeater",
                role="slave",
                ip="192.168.10.80",
            ),
        ]
    )
    for a, c in [
        (1, 0),
        (1, 11),
        (11, 2),
        (11, 5),
        (11, 7),
        (1, 12),
        (12, 3),
        (12, 4),
        (12, 8),
        (1, 9),
        (0, 10),
    ]:
        wifi = c in (3, 4, 8, 9, 10, 12)
        links.append(
            dict(
                a=a,
                b=c,
                kind="WLAN" if wifi else "LAN",
                ports=["AP" if wifi else "LAN:1", ""],
                band=("5 GHz" if c in (9, 12) else "2,4 GHz") if wifi else "",
                signal=-41 - c if wifi else None,
                rx=144 if wifi else 1000,
                tx=72 if wifi else 1000,
                uncertain=a == 11,
                shared=False,
            )
        )
    return dict(nodes=nodes, links=links)
