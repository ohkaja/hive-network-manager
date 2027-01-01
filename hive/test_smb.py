import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

import backups
import main
from router import Stop
from test_backups import BOX, DATA


class SMBTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.share = self.root / "share"
        self.mount = self.share / "NAS"
        self.mount.mkdir(parents=True)
        self.box = dict(BOX, backup_pin="test")
        self.opts = dict(backup_smb="NAS", backup_keep=1, backup_smb_keep=2,
                         backup_password="test-only")
        self.archive = backups.Archive(self.root, self.opts)
        f = patch.object(backups, "SHARE_ROOT", self.share)
        f.start()
        self.addCleanup(f.stop)

    def test_private_defaults(self):
        archive = backups.Archive(self.root, {})
        archive.save_all(self.box, DATA, "")
        self.assertEqual(["primary"], archive.targets())
        self.assertTrue(self.archive.current(self.box))
        self.assertFalse(any(self.mount.iterdir()))

    def test_unmounted_folder(self):
        with self.assertRaisesRegex(Stop, "Intern – gesichert"):
            self.archive.save_all(self.box, DATA, "")
        self.assertFalse(any(self.mount.iterdir()))
        self.assertTrue(self.archive.current(self.box))
        self.assertTrue(self.archive.describe(self.box, "smb")["error"])

    def test_mountinfo(self):
        for kind, mid, path, ok in [("cifs", 7, "/share/NAS", True),
                                   ("smb3", 7, "/share/NAS", True),
                                   ("ext4", 7, "/share/NAS", False),
                                   ("cifs", 8, "/share/NAS", False),
                                   ("cifs", 7, "/share/OTHER", False)]:
            lines = ["mnt_id:\t7\n", f"{mid} 1 0:7 / {path} rw - {kind} server rw"]
            with patch.object(Path, "read_text", side_effect=lines):
                self.assertEqual(ok, backups.mounted_smb(10, Path("/share/NAS")))

    def test_paths(self):
        for name in ("..", "../outside", "/tmp", "a/b", r"\\host\share"):
            a = backups.Archive(self.root, dict(backup_smb=name))
            with self.assertRaises(Stop), a.target("smb"):
                self.fail()
        self.mount.rmdir()
        self.mount.symlink_to(self.root)
        with self.assertRaises(Stop), self.archive.target("smb"):
            self.fail()

    @patch("backups.mounted_smb", return_value=True)
    def test_independent_retention_and_delete(self, _):
        a,b = self.archive,self.box
        for _ in range(3):
            a.save_all(b, DATA, "8.55")
        self.assertEqual(len(a.entries(b)), 1)
        with a.target("smb") as t:
            self.assertEqual(len(t.entries(b)), 2)
            e=t.entries(b)[0]
            self.assertEqual(DATA,t.read(b,e))
            self.assertEqual(e["id"],a.entries(b)[0]["id"])
            t.delete(b,e["token"])
        self.assertTrue(a.current(b))
        self.assertEqual(len(list(self.mount.rglob("*.export"))), 1)
        self.assertFalse(backups.Archive(self.root,dict(backup_smb="Other")).remote.entries(b))

    @patch("backups.mounted_smb", return_value=True)
    def test_single_export(self, _):
        b=self.box
        with patch.multiple(main, keys={b["host"]:"test"}, policy=lambda:{},
                            allowed=lambda *args:True, connect=lambda *args:nullcontext(),
                            inventory=lambda *args:None, save=lambda:None), patch.object(
                                backups, "export", return_value=DATA) as export:
            main.make_backup(self.archive,b)
            export.assert_called_once()
            info=main.backup_info(self.archive,b)
            self.assertTrue(all(x["current"] for x in info["targets"]))

    @patch("backups.mounted_smb", return_value=True)
    def test_secondary_survives_primary_failure(self, _):
        with patch.object(self.archive,"save",side_effect=OSError()), self.assertRaisesRegex(Stop,"SMB – gesichert"):
            self.archive.save_all(self.box,DATA,"")
        self.assertTrue(self.archive.describe(self.box,"smb")["current"])
        self.assertFalse(self.archive.current(self.box))

    @patch("backups.mounted_smb", return_value=True)
    def test_age(self, _):
        a=backups.Archive(self.root,dict(self.opts,backup_keep=5,backup_smb_days=2))
        with patch("backups.time.time",return_value=1000):
            a.save_all(self.box,DATA,"")
        a.save_all(self.box,DATA,"")
        self.assertEqual(len(a.entries(self.box)),2)
        self.assertEqual(len(a.remote.entries(self.box)),1)

    def test_auto_when_only_secondary_fails(self):
        b = self.box
        h = b["host"] = "192.168.10.1"
        with patch.multiple(main, ha=True, boxes={h:b}, keys={h:"test"}, stored={h:"test"},
                            policy=lambda:{}, archive=lambda:self.archive,
                            connect=lambda *args:nullcontext(), inventory=lambda *args:None,
                            save=lambda:None), patch.object(backups, "export", return_value=DATA):
            with self.assertRaisesRegex(Stop, "Automatik ist aktiv"):
                main.backup_action(dict(action="backup_toggle",host=h,mac=b["mac"],enabled=True))
            self.assertTrue(b["backup_auto"])
            self.assertTrue(self.archive.current(b))
