import os
import unittest
from contextlib import contextmanager
from copy import deepcopy
from unittest.mock import patch
import httpx

os.environ["DEMO"]="1"
os.environ["INGRESS"]="0"
import cleanup, main, router, simulation
from topology import short, views


class Cleanup(unittest.TestCase):
    def setUp(self):
        original=deepcopy(simulation.db)
        self.addCleanup(setattr,simulation,"db",original)
        main.deletions.clear()
        self.addCleanup(main.deletions.clear)
        self.addCleanup(main.plans.clear)
        self.a,self.b=simulation.db.values()
        self.r=self.a["landevice106"]
        self.r["wlan_UIDs"]="wlan"+self.r["mac"]

    def preview(self):
        items=main.status()["boxes"]
        targets=[dict(box=b["host"], row=r) for b in items for r in b["rows"] if r["mac"]==self.r["mac"]]
        return main.dispatch(dict(action="preview",op="cleanup",mac=self.r["mac"],targets=targets))

    def apply(self,p):
        return main.dispatch(dict(action="apply",token=p["token"]))

    def test_order_and_return(self):
        p=self.preview()
        self.assertEqual([x["master"] for x in p["preview"]],[False,True])
        self.assertTrue(self.apply(p)["ok"])
        self.a["landevice999"]=dict(self.r,UID="landevice999")
        b=main.status()["boxes"][0]
        self.assertEqual(b["returns"]["landevice999"][0]["uid"],"landevice106")
        self.assertNotIn("returns",b["rows"][-1])
        with patch("main.time.monotonic",return_value=main.time.monotonic()+86500):
            self.assertFalse(main.status()["boxes"][0]["returns"])

    def test_activity_after_preview(self):
        p=self.preview()
        self.b["landevice206"]["active"]="1"
        with self.assertRaises(router.Stop):self.apply(p)
        self.assertIn("landevice106",self.a)

    def test_reservation(self):
        self.r["static_dhcp"]="1"
        with self.assertRaises(router.Stop):self.preview()

    def test_multiple_macs(self):
        self.r["maclist"]="02:00:00:00:00:23"
        with self.assertRaises(router.Stop):self.preview()

    def test_protected_skipped(self):
        self.r["forwardrules_UIDs"]="rule1"
        p=self.preview()
        self.assertEqual(p["preview"][0]["method"],"SKIP")
        self.assertFalse(self.apply(p)["ok"])
        self.assertIn("landevice106",self.a)
        self.assertNotIn("landevice206",self.b)

    def test_unconfirmed_stops(self):
        @contextmanager
        def ignored(b,password):
            with simulation.connect(b,password) as c:
                rest=c.rest
                c.rest=lambda uid,method="GET",body=None: None if method=="DELETE" else rest(uid,method,body)
                yield c
        with patch.object(main,"connect",ignored):
            r=self.apply(self.preview())
            self.assertFalse(r["ok"])
            self.assertEqual(r["completed"],0)
            self.assertFalse(main.deletions)
            self.assertIn("landevice206",self.b)

    def test_compact(self):
        raw={k:self.r[k] for k in ("mac","ip","name","UID","maclist","active","wlan_UIDs","iplist")}
        raw.update(flags="randommac",modification_flags="device_deleteable",deleteable="4")
        c=router.Router(None)
        with patch.object(c,"_devices",return_value=[raw]), patch.object(c,"rest",return_value=raw):
            row=c.rows()[0]
            self.assertEqual(row["static_dhcp"],"")
            args=(main,c,dict(host="192.168.10.8"),row,[row])
            self.assertEqual(cleanup.inspect(*args,dict(master=False,model="FRITZ!Repeater 1200",dhcp=None))["method"],"DELETE")
            with self.assertRaises(router.Stop):cleanup.inspect(*args,dict(master=False,model="FRITZ!Box 7590",dhcp=False))
            raw["modification_flags"]=""
            with self.assertRaises(router.Stop):cleanup.inspect(*args,dict(master=False,model="FRITZ!Repeater 1200",dhcp=False))

    def mixed_delete(self, uid="landevice103"):
        @contextmanager
        def connect(b, password):
            with simulation.connect(b, password) as c:
                if b["host"].endswith(".2"):
                    rows = c.rows
                    c.rows = lambda: [router.compact_row(dict(r, flags="")) for r in rows()]
                yield c
        mock = patch.object(main, "connect", connect)
        mock.start()
        self.addCleanup(mock.stop)
        mac = self.a[uid]["mac"]
        targets = [dict(box=b["host"], uid=r["UID"], row=r) for b in main.status()["boxes"]
                   for r in b["rows"] if r["mac"] == mac]
        return main.dispatch(dict(action="preview", op="delete", mac=mac, targets=targets, with_dhcp=True))

    def test_active_with_compact_peer(self):
        plan = self.mixed_delete()
        self.assertEqual([p["method"] for p in plan["preview"]], ["DELETE","SKIP"])
        self.assertTrue(self.apply(plan)["ok"])
        self.assertNotIn("landevice103", self.a)
        self.assertIn("landevice203", self.b)

    def test_reserved_with_compact_peer(self):
        self.assertTrue(self.apply(self.mixed_delete("landevice105"))["ok"])
        self.assertNotIn("landevice105", self.a)
        self.assertIn("landevice205", self.b)

    def test_compact_change_after_preview(self):
        plan = self.mixed_delete()
        self.b["landevice203"]["active"] = "0"
        with self.assertRaises(router.Stop):
            self.apply(plan)
        self.assertIn("landevice103", self.a)

    def test_sources(self):
        raw=[dict(uid="n-1",device_name="Repeater",device_mac_address="02:00:00:00:00:01",is_meshed=True,mesh_role="slave"),
             dict(uid="n-2",device_mac_address=self.r["mac"],node_interfaces=[
                 dict(type="WLAN",uid="ni-1",source=dict(type="NEXUS TYPE",value="02:00:00:00:00:01"))])]
        b=main.status()["boxes"][0]
        b["_graph"]=short(raw)
        views([b])
        self.assertEqual(b["wlan_sources"]["020000100007"],["Repeater"])

    def test_login_without_username(self):
        calls=[]
        def respond(req):
            calls.append(req.method)
            if req.method=="GET":
                return httpx.Response(200,text="<SessionInfo><Challenge>012abcde</Challenge></SessionInfo>")
            self.assertIn(b"username=&response=012abcde-",req.content)
            return httpx.Response(200,text="<SessionInfo><SID>aaaabbbbccccdddd</SID></SessionInfo>")
        with httpx.Client(base_url="http://test",transport=httpx.MockTransport(respond)) as http:
            router.Router(http).login("","test")
        self.assertEqual(calls,["GET","POST"])
