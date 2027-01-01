import os
import unittest
from copy import deepcopy
from unittest.mock import patch

os.environ["DEMO"] = "1"
os.environ["INGRESS"] = "0"
import main, simulation
from router import Stop


class Cases(unittest.TestCase):
    def setUp(self):
        self.prev = deepcopy(simulation.db)
        self.a, self.b = main.status()["boxes"]

    def tearDown(self):
        simulation.db = self.prev
        main.plans.clear()

    def test_startup_snapshot(self):
        with patch.object(main, "status", wraps=main.status) as status:
            self.assertTrue(main.dispatch(dict(action="startup"))["cached"])
            status.assert_not_called()
            main.snapshot = (main.time.monotonic() - 31, main.snapshot[1])
            self.assertTrue(main.dispatch(dict(action="startup"))["refresh"])
            main.snapshot = (main.time.monotonic() - 301, main.snapshot[1])
            self.assertNotIn("cached", main.dispatch(dict(action="startup")))
            main.dispatch(dict(action="status"))
            self.assertEqual(status.call_count, 2)

    def test_invalidate_before_apply(self):
        self.assertIsNotNone(main.snapshot)
        with self.assertRaises(Stop):
            main.dispatch(dict(action="apply", token="expired"))
        self.assertIsNone(main.snapshot)

    def preview(self, n, op, boxes, value="Test"):
        rows = [b["rows"][n] for b in boxes]
        return main.dispatch(
            dict(
                action="preview",
                op=op,
                value=value,
                mac=rows[0]["mac"],
                targets=[
                    dict(box=b["host"], uid=r["UID"], row=r)
                    for b, r in zip(boxes, rows)
                ],
            )
        )

    def test_retire(self):
        d = simulation.db[self.b["host"]]["landevice206"]
        d.update(
            name="RPT-8",
            manu_name="1",
            maclist=d["mac"] + ",02:00:00:00:09:03",
            nexuspeer_UID="nexuspeer7",
            wlan_UIDs="wlan3",
            deleteable="4",
            modification_flags="device_deleteable_with_config_change",
        )

        def plan():
            return self.preview(6, "retire", [main.status()["boxes"][1]])

        token = plan()["token"]
        d["nexuspeer_UID"] = "nexuspeer8"
        self.assertRaises(Stop, main.dispatch, dict(action="apply", token=token))
        for field, value in [
            ("active", "1"),
            ("forwardrules_UIDs", "rule1"),
            ("static_dhcp", "1"),
            ("maclist", self.a["mac"]),
        ]:
            with patch.dict(d, {field: value}):
                self.assertRaises(Stop, plan)
        main.dispatch(dict(action="apply", token=plan()["token"]))
        self.assertNotIn("landevice206", simulation.db[self.b["host"]])

    def test_change(self):
        p = self.preview(3, "name", [self.a, self.b])
        req = dict(action="apply", token=p["token"])
        self.assertEqual(len(main.dispatch(req)["messages"]), 2)
        self.assertRaises(Stop, main.dispatch, req)

    def test_stale(self):
        p = self.preview(6, "delete", [self.a])
        simulation.db[self.a["host"]]["landevice106"]["active"] = "1"
        self.assertRaises(Stop, main.dispatch, dict(action="apply", token=p["token"]))

    def test_protection(self):
        for n, op, b, value in [
            (1, "name", self.a, "Test"),
            (3, "delete", self.a, ""),
            (3, "reserve", self.b, "192.168.10.197"),
            (3, "reserve", self.a, "192.168.10.39"),
            (3, "reserve", self.a, "192.168.11.48"),
            (3, "name", self.a, "a b"),
        ]:
            self.assertRaises(Stop, self.preview, n, op, [b], value)

    def test_merge(self):
        simulation.db[self.a["host"]]["landevice103"]["maclist"] = "02:00:00:10:00:FE"
        self.assertRaises(Stop, self.preview, 3, "name", [main.status()["boxes"][0]])

    def test_no_role(self):
        with patch.object(main, "detect", return_value=dict(dhcp=None)):
            self.assertRaises(
                Stop, self.preview, 3, "reserve", [self.a], "192.168.10.197"
            )


class MeshTests(unittest.TestCase):
    def item(self, host="192.168.10.1", mac="02:00:00:00:00:01"):
        return dict(host=host, mac=mac, mesh="Unbekannt", locked=False, warnings=[])

    def topology(self, role="master"):
        from roles import parse_nodes

        return parse_nodes(
            {
                "nodes": [
                    dict(
                        device_mac_address="02:00:00:00:00:07",
                        device_mac_address_aliases=["02-00-00-00-00-01"],
                        mesh_role=role,
                        node_interfaces=[dict(mac_address="02:00:00:00:00:02")],
                    )
                ]
            }
        )

    def test_second_box(self):
        a, b = self.item(), self.item("192.168.10.2", "02:00:00:00:00:08")
        b["_nodes"] = self.topology()
        main.resolve([a, b])
        self.assertEqual(a["mesh"], "Mesh-Master")
        self.assertIn(b["host"], a["mesh_source"])
        self.assertNotIn("_nodes", b)

    def test_interface(self):
        a = self.item(mac="02:00:00:00:00:02")
        a["_nodes"] = self.topology("slave")
        main.resolve([a])
        self.assertEqual(a["mesh"], "Mesh-Mitglied")

    def test_contradiction(self):
        a, b = self.item(), self.item("192.168.10.2", "02:00:00:00:00:08")
        a["_nodes"] = self.topology()
        b["_nodes"] = self.topology("slave")
        main.resolve([a, b])
        self.assertEqual(a["mesh"], "Unbekannt")
        self.assertTrue(a["warnings"])


class TopologyTests(unittest.TestCase):
    def test_graph(self):
        maps = main.status()["maps"]
        self.assertEqual(len(maps), 3)
        for data in maps.values():
            seen = set()
            stack = data["trees"] + data["loose"]
            while stack:
                k = stack.pop()
                self.assertNotIn(k, seen)
                seen.add(k)
                stack.extend(data["nodes"][k]["children"])
            self.assertEqual(len(data["nodes"]), len(seen))
        self.assertEqual(len(maps[""]["nodes"]), 13)
        self.assertEqual(len(maps[""]["loose"]), 1)
        self.assertEqual(
            maps[""]["nodes"][maps[""]["trees"][0]]["name"], "Mesh Wohnung"
        )
        self.assertEqual(
            maps["192.168.10.1"]["nodes"][maps["192.168.10.1"]["trees"][0]]["name"],
            "Router Keller",
        )

    def test_alternate(self):
        from topology import forest

        h = next(iter(main.boxes))
        b = dict(
            main.boxes[h], locked=False, rows=[], _graph=simulation.graph(main.boxes[h])
        )
        e = b["_graph"]["links"]
        e.append(dict(e[0], a=0, b=3, shared=True, uncertain=True))
        data = forest([b])
        self.assertEqual(len(data["trees"]), 1)
        self.assertEqual(
            sum(len(x["children"]) for x in data["nodes"]), len(data["nodes"]) - 1
        )
        self.assertTrue(any(x["extra"] for x in data["nodes"]))

    def test_empty(self):
        from topology import forest

        self.assertEqual(forest([]), dict(nodes=[], loose=[], trees=[]))


if __name__ == "__main__":
    unittest.main()
