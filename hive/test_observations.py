from copy import deepcopy
import unittest
from topology import views


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.mac = "02:00:00:00:00:70"
        self.row = dict(UID="landevice1", ip="192.168.10.70", mac=self.mac, maclist="",
                        name="Light", friendly_name="Light", active="1", static_dhcp="0")
        self.master, self.router, self.rep = [
            dict(host="192.168.10."+str(n), name="Box"+str(n), mac=f"02:00:00:00:00:0{n}",
                 rows=[deepcopy(self.row)], mesh="Mesh-Master" if n==2 else "Mesh-Mitglied",
                 dhcp=n==1, operating_mode="Router" if n==1 else "IP-Client", locked=False)
            for n in (2,1,3)]
        self.items=[self.rep,self.router,self.master]
        self.rep["rows"][0].update(name="PC-02",friendly_name="PC-02",ip="")

    def test_replica(self):
        original=deepcopy([b["rows"] for b in self.items])
        graph=views(self.items)[""]
        self.assertEqual(original,[b["rows"] for b in self.items])
        self.assertEqual([b["observations"]["landevice1"]["diagnostic"] for b in self.items],
                         [True,False,False])
        node=next(n for n in graph["nodes"] if n["mac"]=="020000000070")
        self.assertEqual(node["name"],"Light")
        self.assertFalse(node["flags"])

    def test_primary_conflicts(self):
        self.master["rows"][0].update(friendly_name="Other",ip="192.168.10.88")
        graph=views(self.items)[""]
        n=next(n for n in graph["nodes"] if n["mac"]=="020000000070")
        self.assertEqual(n["name"],"Other")
        self.assertEqual(n["ip"],"192.168.10.70")
        self.assertEqual(set(n["flags"]),{"Namensabweichung","IP-Abweichung"})

    def test_real_mac_collision(self):
        self.router["rows"].append(dict(self.row,UID="landevice2",mac="02:00:00:00:00:71",maclist=self.mac))
        views(self.items)
        self.assertIn("mac",[x[2] for x in self.router["mac_notes"]["landevice1"]])

    def test_repeater_only_alias(self):
        self.rep.update(mesh="Unbekannt",operating_mode="Unbekannt")
        self.rep["rows"][0].update(compact=True,maclist="02:00:00:00:00:71",static_dhcp="")
        self.router["rows"].append(dict(self.row,UID="landevice2",mac="02:00:00:00:00:71"))
        views(self.items)
        self.assertFalse(any(b["mac_notes"] for b in self.items))

    def test_mesh_ip_and_link(self):
        self.rep["_graph"]=dict(nodes=[
            dict(id="r",name="AP",mac="020000000003",aliases=[],role="slave"),
            dict(id="d",name="",mac="020000000070",aliases=[],ip="192.168.10.70")],
            links=[dict(a="r",b="d",kind="WLAN",band="2,4 GHz")])
        views(self.items)
        self.assertEqual(self.rep["observations"]["landevice1"],
                         dict(diagnostic=True,ip="192.168.10.70",links=["WLAN · 2,4 GHz · AP"]))
        self.assertEqual(self.rep["rows"][0]["ip"],"")

    def test_real_reservation_stays_visible(self):
        self.rep["rows"][0]["static_dhcp"]="1"
        views(self.items)
        self.assertFalse(self.rep["observations"]["landevice1"]["diagnostic"])
