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
            json.dumps(dict(accounts=self.accounts, max_changes=n))
        )

    def job(self, **params):
        return namesync.process(main, dict(self.cmd, **params))

    def test_shared_login_opt_in(self):
        self.accounts.pop()
        self.save()
        self.assertTrue(self.job(mode="preview")["error"])
        with patch.dict(main.boxes[self.dst],shared=True), patch.dict(main.stored):
            main.stored[self.dst] = main.seal(main.boxes[self.dst],"dummy")
            self.assertFalse(self.job(mode="preview")["error"])
            main.boxes[self.dst]["paused"] = True
            self.assertTrue(self.job(mode="preview")["error"])

    def test_fixed_source(self):
        path = main.folder / "options.json"
        options = json.loads(path.read_text())
        options["fixed_source"] = self.src
        path.write_text(json.dumps(options))
        with patch.object(main, "connect") as connect:
            self.assertTrue(self.job(source=self.dst, target=self.src)["error"])
            connect.assert_not_called()
        self.assertFalse(self.job(mode="preview")["error"])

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
