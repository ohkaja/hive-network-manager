import os, json, tempfile, unittest
from copy import deepcopy
from unittest.mock import patch
from pathlib import Path

os.environ["DEMO"] = "1"
os.environ["INGRESS"] = "0"
import main, simulation, namesync


class SyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old = deepcopy(simulation.db)
        self.addCleanup(setattr, simulation, "db", old)
        folder = patch.object(main, "folder", Path(tmp.name))
        folder.start()
        self.addCleanup(folder.stop)
        self.accounts = [dict(b, password="secret") for b in main.boxes.values()]
        self.src, self.dst = simulation.db.keys()
        self.cmd = dict(
            command="sync_names", source=self.src, target=self.dst, mode="apply"
        )
        simulation.db[self.src]["landevice103"].update(
            manu_name="1", friendly_name="Gartenlicht", name="Gartenlicht"
        )
        self.save()

    def save(self, n=10):
        (main.folder / "options.json").write_text(
            json.dumps(dict(accounts=self.accounts, max_changes=n, allow_auto_apply=True))
        )

    def job(self, **params):
        return namesync.process(main, dict(self.cmd, **params))

    def test_grouped_options(self):
        opts = dict(fritzbox=dict(accounts=self.accounts, read_only=True, max_changes=5,
                                  allow_auto_apply=True, fixed_source=self.src),
                    backup=dict(backup_password="testOnly", backup_hours=7, backup_keep=3,
                                backup_storage="share", backup_max_age=9))
        path = main.folder / "options.json"
        path.write_text(json.dumps(opts))
        with patch.object(main, "ha", True):
            self.assertTrue(main.policy()["read_only"])
            self.assertNotIn("accounts", main.policy())
            self.assertNotIn("backup_password", main.policy())
        self.assertIn("Nur-Lese", self.job()["error"])
        self.assertFalse(self.job(mode="preview")["error"])
        self.assertEqual(main.archive().config(), dict(ready=True, path="/share/HIFE/Backups",
                                                       age=9, interval=7, keep=3, primary="Share",
                                                       days=0, smb="", smb_keep=30, smb_days=0))
        opts["backup"]["backup_password"] = ""
        opts["backup_password"] = "previous"
        path.write_text(json.dumps(opts))
        self.assertFalse(main.archive().config()["ready"])

    def test_shared_login_opt_in(self):
        self.accounts.pop()
        self.save()
        self.assertTrue(self.job(mode="preview")["error"])
        with patch.dict(main.boxes[self.dst],shared=True), patch.dict(main.stored):
            main.stored[self.dst] = main.seal(main.boxes[self.dst],"dummy")
            self.assertFalse(self.job(mode="preview")["error"])
            main.boxes[self.dst]["paused"] = True
            self.assertTrue(self.job(mode="preview")["error"])

    def test_skipped_profile_data(self):
        x = simulation.db[self.src]["landevice103"]
        x["manu_name"] = "0"
        result = self.job(mode="preview")
        entry = next(r for r in result["skipped"] if r["mac"] == x["mac"])
        self.assertEqual((entry["name"],entry["ip"]),("Gartenlicht",x["ip"]))
        self.assertIn("manuell",entry["reason"])
        del simulation.db[self.dst]["landevice203"]
        self.assertTrue(any(r["name"]=="Gartenlicht" and "Kein Zielprofil" in r["reason"]
                            for r in self.job(mode="preview")["skipped"]))

    def test_skip_vpn(self):
        checked = self.job(mode="preview")["checked"]
        for host, uid in [(self.src,"landevice103"),(self.dst,"landevice203")]:
            with patch.dict(simulation.db[host][uid], flags="vpn"):
                result = self.job()
                self.assertEqual(result["checked"], checked-1)
                self.assertFalse(result["changes"])
        self.assertEqual(simulation.db[self.dst]["landevice203"]["name"],"Licht-Garten")

    def test_matched_repeater_never_written(self):
        x = simulation.db[self.src]["landevice103"]
        y = simulation.db[self.dst]["landevice203"]
        aliases = "02:00:00:10:01:AA,02:00:00:10:01:BB"
        for row, mac in zip((x,y),aliases.split(",")):
            row.update(mac=mac, maclist=aliases, friendly_name="RPT-3", name="RPT-3")
        matched = self.job()
        self.assertFalse(matched["changes"])
        y["maclist"] = ""
        separate = self.job()
        self.assertEqual(separate["same"]+1,matched["same"])
        self.assertTrue(any(r["mac"]==x["mac"] for r in separate["skipped"]))

    def test_fixed_source(self):
        path = main.folder / "options.json"
        options = json.loads(path.read_text())
        options["fixed_source"] = self.src
        path.write_text(json.dumps(options))
        with patch.object(main, "connect") as connect:
            self.assertTrue(self.job(source=self.dst, target=self.src)["error"])
            connect.assert_not_called()
        self.assertFalse(self.job(mode="preview")["error"])

    def test_device_selection(self):
        src, dst = ["mac/" + entry["mac"].lower() for entry in self.accounts]
        result = self.job(source=src, target=dst, mode="preview")
        self.assertFalse(result["error"])
        self.assertEqual((result["source"], result["target"]), (self.src, self.dst))
        self.assertEqual(result["checked"], result["same"]+len(result["changes"])+len(result["skipped"]))
        with patch.object(main, "connect") as conn:
            for value in ("mac/invalid", "mac/02:00:00:00:00:FE", dst):
                self.assertTrue(self.job(source=value)["error"])
            conn.assert_not_called()

    def test_policy_blocks_before_login(self):
        path = main.folder / "options.json"
        for policy in ({}, {"read_only":True,"allow_auto_apply":True},
                       {"allowed_boxes":self.src,"allow_auto_apply":True},
                       {"allowed_directions":self.dst+">"+self.src,"allow_auto_apply":True}):
            path.write_text(json.dumps(dict(accounts=self.accounts, **policy)))
            with patch.object(main, "connect") as conn:
                self.assertTrue(self.job()["error"])
                conn.assert_not_called()
        path.write_text(json.dumps(dict(accounts=self.accounts, read_only=True,
            allowed_boxes=self.src+", "+self.dst, allowed_directions=self.src+" > "+self.dst)))
        self.assertFalse(self.job(mode="preview")["error"])
        with patch.object(main, "ha", True), patch.object(main,"connect") as conn:
            with self.assertRaises(main.Stop):
                main.change({})
            path.write_text(json.dumps(dict(allowed_boxes=self.src)))
            for action in ("add","dns","detail"):
                with self.assertRaises(main.Stop):
                    main.dispatch(dict(action=action, host=self.dst))
            conn.assert_not_called()

    def test_blueprint_limit(self):
        self.assertEqual(self.job(mode="preview",max_changes=2)["limit"],2)
        self.assertEqual(self.job(mode="preview",max_changes=99)["limit"],10)
        self.assertTrue(self.job(max_changes=True)["error"])

    def test_automation_status_reference(self):
        result = self.job(mode="preview", automation="automation.hife_sync")
        self.assertEqual(result["automation"], "automation.hife_sync")
        self.assertFalse(result["error"])
        self.assertNotIn("automation", self.job(mode="preview"))
        self.assertNotIn("automation", self.job(mode="preview", automation=""))
        with patch.object(main, "connect") as conn:
            for invalid in ("switch.desk", "automation.x/other", True):
                self.assertTrue(self.job(automation=invalid)["error"])
            conn.assert_not_called()

    def test_preview(self):
        before = deepcopy(simulation.db)
        r = self.job(mode="preview")
        self.assertEqual(len(r["changes"]), 1)
        self.assertEqual(before, simulation.db)
        self.assertNotIn("secret", json.dumps(r))

    def test_apply(self):
        before = deepcopy(simulation.db)
        result = self.job()
        self.assertFalse(result["error"])
        self.assertEqual(result["changes"][0]["state"], "Bestätigt")
        before[self.dst]["landevice203"].update(
            name="Gartenlicht", friendly_name="Gartenlicht", manu_name="1"
        )
        self.assertEqual(before, simulation.db)
        self.assertFalse(self.job()["changes"])

    def test_exclude(self):
        self.assertFalse(
            self.job(exclude=[simulation.db[self.src]["landevice103"]["mac"]])[
                "changes"
            ]
        )

    def test_wrong_router(self):
        self.accounts[0]["mac"] = "02:00:00:00:00:FF"
        self.save()
        self.assertTrue(self.job()["error"])

    def test_limit(self):
        self.save(1)
        simulation.db[self.src]["landevice104"].update(name="Waschraum",friendly_name="Waschraum")
        before = deepcopy(simulation.db)
        self.assertTrue(self.job(manual_only=False)["error"])
        self.assertEqual(simulation.db, before)

    def test_merged(self):
        simulation.db[self.src]["landevice103"]["maclist"] = "02:00:00:00:00:EF"
        self.assertFalse(self.job()["changes"])

    def test_input(self):
        msg = json.dumps(dict(self.cmd, mode="preview")).encode()
        with patch.object(
            namesync.os, "read", side_effect=[msg[:5], msg[5:] + b"\n" + msg, b""]
        ):
            namesync.listen(main)
        self.assertEqual(
            json.loads((main.folder / "sync.json").read_text())["mode"], "preview"
        )

    def test_commands(self):
        for args in [
            dict(command="delete"),
            dict(target=self.src),
            dict(mode="write"),
            dict(manual_only="false"),
        ]:
            self.assertTrue(self.job(**args)["error"])
