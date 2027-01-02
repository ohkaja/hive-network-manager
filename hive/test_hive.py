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

    def offline_plan(self, mac="02:00:00:10:00:07", addr="192.168.10.87"):
        return main.dispatch(dict(action="preview", op="reserve", mac=mac, value=addr,
                                  targets=[dict(box=self.a["host"], uid="", row=None)]))

    def test_model_sources(self):
        from topology import fritz_models, short
        addr = "02:01:02:03:04:05"
        graph = short([dict(uid="node", device_model="FRITZ!Repeater 2400",
                            device_mac_address=addr, node_interfaces=[dict(mac_address="02:01:02:03:04:06")])])
        peer = dict(rows=[dict(mac=addr, UID="one")], profile_models={"one":"FRITZ!Box 7590"})
        result = fritz_models([dict(_graph=graph), peer])
        self.assertEqual(len(result["020102030405"]), 2)
        self.assertEqual(result["020102030406"], ["FRITZ!Repeater 2400"])
        self.assertFalse(fritz_models([dict(mac=addr, model="Switch"), dict(peer, locked=True)]))

    def test_display_inventory_optional_model(self):
        from router import Router
        r = Router(None)
        row = dict(self.a["rows"][0], modelname="FRITZ!Box 7590")
        with patch.object(r, "_devices", return_value=[row]):
            rows, models = r.display_rows()
            self.assertEqual(rows, r.rows())
            self.assertEqual(models, {row["UID"]:row["modelname"]})
        with patch.object(r, "_devices", side_effect=[Stop("unsupported"), [row]]):
            self.assertEqual(r.display_rows(), (rows, {}))

    def test_create_http_contract(self):
        import httpx, json
        from router import Router
        body = dict(mac="02:00:00:10:00:07", ip="192.168.10.87", static_dhcp="1")
        calls = []
        def respond(request):
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/api/v0/generic/landevice/landevice")
            self.assertEqual(request.headers["Authorization"], "AVM-SID demo")
            self.assertEqual(json.loads(request.content), body)
            calls.append(request)
            return httpx.Response(400 if len(calls)==1 else 201)
        with httpx.Client(base_url="http://router.test", transport=httpx.MockTransport(respond)) as http:
            router = Router(http)
            router.sid = "demo"
            with self.assertRaisesRegex(Stop, "HTTP 400"):
                router.create_reservation(body)
            self.assertEqual(len(calls), 1)
            router.create_reservation(body)
            self.assertEqual(len(calls), 2)

    def test_create_peer_only(self):
        target = simulation.db[self.a["host"]]
        del target["landevice106"]
        peer = simulation.db[self.b["host"]]["landevice206"]
        peer.update(ip="", iplist="")
        original = deepcopy(peer)
        p = self.offline_plan()
        self.assertEqual(p["preview"][0]["method"], "POST")
        self.assertEqual(len(target), 10)
        self.assertTrue(main.dispatch(dict(action="apply", token=p["token"]))["ok"])
        self.assertEqual(peer, original)
        new = [x for x in target.values() if x["mac"] == peer["mac"]]
        self.assertEqual([(x["ip"], x["static_dhcp"]) for x in new], [("192.168.10.87","1")])

    def test_blank_offline_profile(self):
        target = simulation.db[self.a["host"]]["landevice106"]
        target.update(ip="", iplist=[])
        p = self.preview(6, "reserve", [main.status()["boxes"][0]], "192.168.10.87")
        self.assertEqual(p["preview"][0]["method"], "PUT")
        self.assertTrue(main.dispatch(dict(action="apply", token=p["token"]))["ok"])
        self.assertEqual(target["static_dhcp"], "1")

    def test_offline_race(self):
        target = simulation.db[self.a["host"]]
        original = target.pop("landevice106")
        p = self.offline_plan()
        target["landevice106"] = original
        with self.assertRaises(Stop):
            main.dispatch(dict(action="apply", token=p["token"]))
        self.assertEqual(original["static_dhcp"], "0")

    def test_reservation_guards(self):
        with self.assertRaises(Stop):
            self.offline_plan()
        del simulation.db[self.a["host"]]["landevice106"]
        for addr in ["192.168.10.1","192.168.10.39","192.168.10.255","192.168.11.87","192.168.10.88"]:
            with self.assertRaises(Stop):
                self.offline_plan(addr=addr)
        for mac in ["01:00:00:00:00:42","00:00:00:00:00:00","wrong",self.b["mac"]]:
            with self.assertRaises(Stop):
                self.offline_plan(mac)
        with patch.object(main, "lookup", return_value=None), self.assertRaises(Stop):
            self.offline_plan()
        with patch.object(main, "detect", return_value=dict(dhcp=True,mask="255.255.255.0",
                         reserved=["192.168.10.87"])), self.assertRaises(Stop):
            self.offline_plan()

    def test_post_once_require_readback(self):
        from contextlib import contextmanager
        from unittest.mock import Mock
        post = Mock()
        @contextmanager
        def fake(b,password):
            with simulation.connect(b,password) as c:
                c.create_reservation = post
                yield c
        with patch.object(main,"connect",fake):
            p = self.offline_plan("02:00:00:11:12:34","192.168.10.199")
            self.assertFalse(main.dispatch(dict(action="apply", token=p["token"]))["ok"])
        post.assert_called_once_with(dict(mac="02:00:00:11:12:34",ip="192.168.10.199",static_dhcp="1"))

    def test_offline_peer_conflicts(self):
        del simulation.db[self.a["host"]]["landevice106"]
        p = self.offline_plan()
        simulation.db[self.b["host"]]["landevice207"]["ip"] = "192.168.10.87"
        with self.assertRaises(Stop):
            main.dispatch(dict(action="apply", token=p["token"]))
        self.assertEqual(len(simulation.db[self.a["host"]]), 10)

    def test_certificate_display_without_backup(self):
        box = dict(self.a)
        host = box["host"]
        with patch.object(main, "ha", True), patch.object(main, "policy", return_value={}), \
             patch.object(main, "boxes", {host:box}), patch.object(main, "archive") as store, \
             patch.object(main.backups, "certificate", return_value="AB"*32), \
             patch.object(main, "make_backup") as write:
            store.return_value.config.return_value = {"ready":False}
            for previous, expected in [(None,None), ("AB"*32,True), ("CD"*32,False)]:
                box["backup_pin"] = previous
                result = main.backup_action(dict(action="backup_probe",host=host,mac=box["mac"]))
                self.assertIs(result["match"], expected)
                self.assertEqual(box["backup_pin"], previous)
            with self.assertRaises(Stop):
                main.backup_action(dict(action="backup_now",host=host,mac=box["mac"]))
            write.assert_not_called()

    def test_vpn_marker(self):
        profile = simulation.db[self.a["host"]]["landevice106"]
        profile.update(mac="", maclist="", flags="vpn")
        for flags, expected in [("vpn", True), ("other, vpn", True), (["VPN"], True),
                                ("", False), ("vpn_client", False), (None, False)]:
            profile["flags"] = flags
            row = main.status()["boxes"][0]["rows"][6]
            self.assertEqual(row.get("vpn", False), expected)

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

    def preview(self, n, op, boxes, value="Test", **options):
        rows = [b["rows"][n] for b in boxes]
        return main.dispatch(
            dict(
                action="preview",
                **options,
                op=op,
                value=value,
                mac=rows[0]["mac"],
                targets=[
                    dict(box=b["host"], uid=r["UID"], row=r)
                    for b, r in zip(boxes, rows)
                ],
            )
        )

    def combined(self):
        return self.preview(2,"delete",main.status()["boxes"],with_dhcp=True)

    def test_combined(self):
        plan = self.combined()
        self.assertEqual(plan["preview"][0]["reservation"],"192.168.10.16")
        result = main.dispatch(dict(action="apply",token=plan["token"]))
        self.assertTrue(result["ok"])
        self.assertEqual(result["completed"],2)
        self.assertNotIn("landevice102",simulation.db[self.a["host"]])
        self.assertNotIn("landevice202",simulation.db[self.b["host"]])

    def test_combined_ambiguous_ip(self):
        row = simulation.db[self.a["host"]]["landevice102"]
        row["iplist"][0]["entry"].append(dict(addrtype="IPv4",ip="192.168.10.64"))
        self.assertRaises(Stop,self.combined)

    def test_combined_changed(self):
        token = self.combined()["token"]
        simulation.db[self.b["host"]]["landevice202"]["blocked"]="1"
        self.assertRaises(Stop,main.dispatch,dict(action="apply",token=token))
        self.assertEqual(simulation.db[self.a["host"]]["landevice102"]["static_dhcp"],"1")

    def test_combined_failures(self):
        from contextlib import contextmanager
        for mode in ("no_release","no_delete","changed_mac","second_delete","timeout"):
            with self.subTest(mode=mode):
                simulation.db=deepcopy(self.prev)
                token=self.combined()["token"]
                first=simulation.db[self.a["host"]]["landevice102"]
                @contextmanager
                def fault(box,password):
                    with simulation.connect(box,password) as c:
                        original=c.rest
                        def rest(uid,method="GET",body=None):
                            if method=="PUT" and body["static_dhcp"]=="0":
                                if mode=="no_release":
                                    return
                                if mode=="timeout":
                                    original(uid,method,body)
                                    raise TimeoutError()
                            if method=="DELETE":
                                if mode=="changed_mac":
                                    first["mac"]="02:00:00:AA:BB:01"
                                if mode!="second_delete" or uid=="landevice102":
                                    return
                            return original(uid,method,body)
                        c.rest=rest
                        yield c
                with patch.object(main,"connect",fault):
                    result=main.dispatch(dict(action="apply",token=token))
                self.assertFalse(result["ok"])
                self.assertEqual(first["static_dhcp"],"0" if mode=="changed_mac" else "1")
                self.assertEqual(result["completed"],int(mode=="second_delete"))

    def test_repeater_across_boxes(self):
        for j, b in enumerate((self.a, self.b)):
            d = simulation.db[b["host"]]["landevice" + str(j+1) + "03"]
            aliases = ["02:00:00:00:AB:01", "02:00:00:00:AB:02"]
            d.update(name="RPT-9", friendly_name="RPT-9", mac=aliases[j],
                     maclist=",".join(aliases), nexuspeer_UID="nexuspeer9")
        def plan():
            return self.preview(3, "delete", main.status()["boxes"])["token"]
        token = plan()
        self.assertRaises(Stop, main.dispatch, dict(action="apply",token=token))
        with patch.dict(d, {"static_dhcp":"1"}):
            self.assertRaises(Stop, plan)
        with patch.dict(d, {"maclist":aliases[1]}):
            self.assertRaises(Stop, plan)
        with patch.dict(d, {"name":"Other", "friendly_name":"Other"}):
            self.assertRaises(Stop, plan)
        response=main.dispatch(dict(action="apply",token=plan(),mesh_confirm=True))
        self.assertEqual(response["completed"],2)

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
            return self.preview(6, "delete", main.status()["boxes"])

        token = plan()["token"]
        d["nexuspeer_UID"] = "nexuspeer8"
        self.assertRaises(Stop, main.dispatch, dict(action="apply", token=token))
        for field, value in [
            ("active", "unknown"),
            ("forwardrules_UIDs", "rule1"),
            ("static_dhcp", "1"),
            ("maclist", self.a["mac"]),
        ]:
            with patch.dict(d, {field: value}):
                self.assertRaises(Stop, plan)
        main.dispatch(dict(action="apply", token=plan()["token"]))
        self.assertNotIn("landevice206", simulation.db[self.b["host"]])

    def test_active_repeater_confirmation(self):
        simulation.db[self.b["host"]]["landevice203"].update(name="RPT-8",nexuspeer_UID="nexuspeer8")
        def plan():
            return self.preview(3,"delete",main.status()["boxes"])["token"]
        self.assertRaises(Stop,main.dispatch,dict(action="apply",token=plan()))
        self.assertIn("landevice103",simulation.db[self.a["host"]])
        self.assertTrue(main.dispatch(dict(action="apply",token=plan(),mesh_confirm=True))["ok"])

    def test_all_or_no_preview(self):
        for box in (self.a, self.b):
            with self.assertRaisesRegex(Stop, "Zuordnung"):
                self.preview(3, "delete", [box])
        with patch.dict(main.keys):
            main.keys.pop(self.b["host"])
            with self.assertRaisesRegex(Stop, "entsperren"):
                self.preview(3, "delete", [self.a,self.b])

    def test_single_match(self):
        del simulation.db[self.b["host"]]["landevice203"]
        plan = self.preview(3,"delete",[self.a])
        result = main.dispatch(dict(action="apply",token=plan["token"]))
        self.assertTrue(result["ok"])
        self.assertEqual(result["completed"],1)

    def test_delete_live_and_named(self):
        d = simulation.db[self.a["host"]]["landevice103"]
        d.update(manu_name="1", mesh_UIDs="3", wlan_UIDs="wlan3", deleteable="4",
                 modification_flags="device_deleteable_with_config_change")
        plan = self.preview(3,"delete",main.status()["boxes"])
        result = main.dispatch(dict(action="apply",token=plan["token"]))
        self.assertTrue(result["ok"])
        self.assertEqual(result["completed"],2)
        for h, uid in [(self.a["host"],"landevice103"), (self.b["host"],"landevice203")]:
            self.assertNotIn(uid,simulation.db[h])

    def test_partial(self):
        from contextlib import contextmanager
        @contextmanager
        def fail_second(b, password):
            with simulation.connect(b,password) as c:
                original = c.rest
                def rest(uid, method="GET", body=None):
                    if method == "DELETE" and b["host"] == self.b["host"]:
                        raise Stop("Testfehler")
                    return original(uid,method,body)
                c.rest = rest
                yield c
        plan = self.preview(3,"delete",[self.a,self.b])
        with patch.object(main, "connect", fail_second):
            result = main.dispatch(dict(action="apply",token=plan["token"]))
        self.assertFalse(result["ok"])
        self.assertEqual(result["completed"],1)
        self.assertIn("Testfehler",result["messages"][1])
        self.assertIn("landevice203",simulation.db[self.b["host"]])

    def test_protected_peer_stops_all(self):
        for key in ["blocked","static_dhcp","forwardrules_UIDs","user_UIDs","nexuspeer_UID","ipv6firewallrules_UIDs"]:
            with patch.dict(simulation.db[self.b["host"]]["landevice203"],{key:"1"}):
                self.assertRaises(Stop,self.preview,3,"delete",main.status()["boxes"])
        self.assertIn("landevice103",simulation.db[self.a["host"]])

    def test_saved_login(self):
        import json, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp, patch.object(main,"folder",Path(tmp)), \
                patch.object(main,"config",Path(tmp)/"boxes.json"), patch.object(main,"demo",False), \
                patch.object(main,"boxes",deepcopy(main.boxes)), patch.dict(main.keys), patch.dict(main.stored):
            host = self.a["host"]
            args = dict(host=host, user="example", password="dummy-password",remember=True)
            data = main.dispatch(dict(action="add",**args))
            self.assertNotIn("dummy-password",main.config.read_text())
            self.assertNotIn(main.stored[host],json.dumps(data))
            main.keys.clear()
            main.restore()
            self.assertEqual(main.keys[host],args["password"])
            main.dispatch(dict(action="lock",host=host))
            main.restore()
            self.assertNotIn(host,main.keys)
            main.dispatch(dict(action="forget",host=host))
            self.assertNotIn(host,main.stored)
            self.assertNotIn("_sealed",main.config.read_text())

    def test_change(self):
        p = self.preview(3, "name", [self.a, self.b])
        req = dict(action="apply", token=p["token"])
        self.assertEqual(len(main.dispatch(req)["messages"]), 2)
        self.assertRaises(Stop, main.dispatch, req)

    def test_stale(self):
        p = self.preview(6, "delete", [self.a,self.b])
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


class MacTests(unittest.TestCase):
    # Synthetic addresses only. The same repeater is seen by two independent boxes.
    def setUp(self):
        self.addresses = [f"02:00:00:77:00:{i:02X}" for i in range(10)]
        self.boxes = [
            dict(name=label, rows=[dict(UID=f"landevice{i}", name="Repeater",
                 friendly_name="Repeater", mac=self.addresses[0],
                 maclist=",".join(self.addresses), ip="192.168.10.80")])
            for i, label in enumerate(["Router", "Master"])
        ]
        self.a, self.b = (b["rows"][0] for b in self.boxes)

    def notes(self, kind):
        from topology import mac_findings
        mac_findings(self.boxes)
        return [text for b in self.boxes for notes in b["mac_notes"].values()
                for _, text, group in notes if group == kind]

    def test_repeater_without_topology(self):
        self.b.update(mac=self.addresses[1], maclist=",".join(reversed(self.addresses)))
        self.assertFalse(self.notes("mac"))
        self.assertEqual(len(self.notes("mesh")),2)
        self.assertEqual(len({k for b in self.boxes for k in b["repeater_groups"].values()}),1)
        for override in (dict(ip="192.168.10.81"), dict(friendly_name="Other"),
                         dict(maclist=",".join(self.addresses[:-1]))):
            with patch.dict(self.b,override):
                self.assertTrue(self.notes("mac"))
                self.assertFalse(self.boxes[0]["repeater_groups"])
        for mac in (self.addresses[-1], "02:00:00:01:AB:99"):
            self.boxes[1]["rows"].append(dict(self.a, UID="extra", mac=mac, maclist="",
                ip=self.a["ip"] if mac not in self.addresses else "192.168.10.90"))
            self.assertTrue(self.notes("mac"))
            self.assertFalse(self.boxes[0]["repeater_groups"])
            self.boxes[1]["rows"].pop()

    def test_equal_lists(self):
        self.b["maclist"] = ",".join(reversed(self.addresses * 2)).lower().replace(":", "-")
        self.assertFalse(self.notes("mac"))
        self.assertFalse(self.notes("alias"))

    def test_one_box(self):
        self.boxes.pop()
        self.assertFalse(self.notes("mac"))

    def test_differing_lists(self):
        self.b["maclist"] = ",".join(self.addresses[:-1])
        self.assertFalse(self.notes("mac"))
        self.assertIn(self.addresses[-1], self.notes("alias")[0])

    def test_shelly_merged(self):
        self.a.update(name="Light", maclist=self.addresses[1])
        self.b.update(name="Desk", friendly_name="Desk", mac=self.addresses[1], maclist="")
        hits = self.notes("mac")
        self.assertEqual(len(hits), 2)
        for text in hits:
            for value in ("Router", "Master", "Desk", self.addresses[1], "landevice0", "landevice1"):
                self.assertIn(value, text)

    def test_duplicate_local_uid_profiles(self):
        self.boxes[0]["rows"].append(dict(self.a, UID="landevice3"))
        self.assertEqual(len(self.notes("mac")), 2)

    def test_confirmed_interfaces(self):
        from topology import short
        self.b["mac"] = self.addresses[1]
        self.boxes[0]["_graph"] = short([dict(uid="node1", device_model="FRITZ!Repeater 2400",
            device_mac_address=self.addresses[0], device_mac_address_aliases=self.addresses[2:],
            node_interfaces=[dict(mac_address=self.addresses[1])])])
        self.assertFalse(self.notes("mac"))
        self.b["ip"] = "192.168.10.81"
        self.assertEqual(len(self.notes("mac")), 2)

    def test_dual_band_disjoint(self):
        self.a["maclist"] = ""
        self.b.update(mac=self.addresses[1], maclist="")
        self.boxes[0]["_graph"] = dict(nodes=[dict(role="repeater",
            mac=self.a["mac"], aliases=[self.b["mac"]])])
        self.assertEqual(len(self.notes("mesh")), 2)
        self.assertIn(self.b["mac"].replace(":", ""),self.boxes[0]["mesh_peers"][self.a["UID"]])
        self.b["ip"] = "192.168.10.81"
        self.notes("mesh")
        self.assertFalse(self.boxes[0]["mesh_peers"])

    def test_shelly_id_warning(self):
        self.a["name"] = "ShellyPlusPlugS-020000770001"
        self.assertIn(self.addresses[1], self.notes("alias")[0])
        self.assertFalse(self.notes("mac"))

    def test_real_collision_despite_same_lists(self):
        self.boxes[0]["rows"].append(dict(self.a, UID="landevice3", friendly_name="Plug",
                                          mac=self.addresses[2], maclist=""))
        self.assertTrue(any("Plug" in note for note in self.notes("mac")))


if __name__ == "__main__":
    unittest.main()


class DockerContextTests(unittest.TestCase):
    def test_copy_sources_in_allowlist(self):
        from pathlib import Path
        root = Path(__file__).parent
        rules = (root / ".dockerignore").read_text().splitlines()
        self.assertEqual(rules[0], "*")
        for line in (root / "Dockerfile").read_text().splitlines():
            if line.startswith("COPY "):
                for filename in line.split()[1:-1]:
                    with self.subTest(filename=filename):
                        self.assertTrue((root / filename).is_file())
                        self.assertIn("!" + filename, rules)
