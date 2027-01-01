import json
import shutil
import ssl
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

import backups
from router import Stop

BOX = dict(name="Test", host="127.0.0.1", mac="02:00:00:00:00:01", user="test")
DATA = (b"**** FRITZ!Box 7590 CONFIGURATION EXPORT\r\nPassword=$$$demo\r\n"
        b"FirmwareVersion=154.08.55\r\n" + b"x"*900 + b"\r\n**** END OF EXPORT 12345678 ****\r\n")


class BackupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = backups.Store(self.root, dict(backup_keep=2, backup_password="test-password!"))

    def target(self, raw):
        root = backups.ET.Element("response")
        backups.ET.SubElement(root, "{urn:test}NewX_AVM-DE_ConfigFileURL").text = raw
        return backups.download_target(root, BOX)

    def test_local_export_variants(self):
        for prefix in ("", "/", "https://fritz.box/", "https://test:49443/",
                       "https://test.fritz.box./", "http://127.0.0.1:49000/",
                       "https://169.254.1.1:49443/", "https://[fd00::1]:49443/"):
            with self.subTest(prefix=prefix):
                url = self.target("  " + prefix + "export?x=a%2Fb&x=3+4  ")
                self.assertEqual(str(url), "https://127.0.0.1:49443/export?x=a%2Fb&x=3+4")
        self.assertEqual(self.target("/export").raw_path, b"/export")

    def test_download_port(self):
        for port in (34629, 53121, 65535):
            target = self.target(f"https://fritz.box:{port}/cfg?sid=demo")
            self.assertEqual(str(target), f"https://127.0.0.1:{port}/cfg?sid=demo")
        with self.assertRaises(Stop):
            self.target("https://example.org:34629/cfg?sid=demo")

    def test_invalid_export_targets(self):
        for raw in ("", "//example.org/x", "https://example.org/export",
                    "https://fritz.box@other/x", "https://fritz.box:22/x", "https://fritz.box:0/x", "https://fritz.box:65536/x",
                    "https://fritz.box:bad/x", "https://fritz.box//other",
                    "ftp://fritz.box/file", "/../../path", "https://[bad", "/x#bad"):
            with self.subTest(raw=raw), self.assertRaises(Stop) as err:
                self.target(raw + "?sid=private")
            self.assertNotIn("private", str(err.exception))

    def test_password_minimum(self):
        for length, ready in [(0, False), (7, False), (8, True), (12, True)]:
            with self.subTest(length=length):
                store = backups.Store(self.root, {"backup_password": "x" * length})
                self.assertIs(store.config()["ready"], ready)

    def test_retention_and_integrity(self):
        a,b,c = [self.store.save(BOX, DATA, "8.55") for _ in range(3)]
        self.assertFalse(self.store.path(BOX, a).exists())
        self.assertEqual(self.store.entries(BOX), [c,b])
        self.assertEqual(self.store.current(BOX), c["time"])
        with patch("backups.time.time", return_value=c["time"]+86401):
            self.assertIsNone(self.store.current(BOX))
        self.store.path(BOX, c).write_bytes(b"edited")
        self.store.delete(BOX, b["token"])
        self.assertIsNone(self.store.current(BOX))
        with self.assertRaises(Stop):
            self.store.read(BOX,c)
        self.assertNotIn("test-password!", json.dumps(self.store.config()))

    def test_incomplete(self):
        for bad in [b"<html>Login</html>", DATA[:-12], DATA.replace(b"Password=", b"")]:
            with self.assertRaises(Stop):
                self.store.save(BOX,bad,"")
        self.assertFalse(self.store.entries(BOX))

    def test_waiver_per_box(self):
        import main
        with patch.multiple(main, ha=True, boxes={"x": BOX, "y": dict(BOX, mac="02:00:00:00:00:02")},
                            plans={}, archive=lambda:self.store), patch.object(main, "change") as change:
            change.return_value = [dict(box=h,repeater=False) for h in ("x","y")]
            def apply(waived):
                token = main.dispatch(dict(action="preview"))["token"]
                return main.dispatch(dict(action="apply",token=token,waived=waived))
            with self.assertRaises(Stop):
                apply(["y"])
            self.store.save(BOX,DATA,"")
            self.assertTrue(apply(["y"]))

    @unittest.skipUnless(shutil.which("openssl"), "OpenSSL CLI required")
    def test_https(self):
        pem = str(self.root / "test.pem")
        subprocess.run(["openssl","req","-newkey","rsa:2048","-nodes","-x509","-days","1",
                        "-subj","/CN=test","-keyout",pem,"-out",pem],check=True,stderr=subprocess.PIPE)
        class Stub(BaseHTTPRequestHandler):
            def handle(self):
                try:
                    super().handle()
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def log_message(self,*a):
                pass

            def answer(self,data):
                if not self.headers.get("Authorization","").startswith("Digest "):
                    self.send_response(401)
                    self.send_header("WWW-Authenticate",'Digest realm="box", nonce="abc", qop="auth"')
                    self.end_headers()
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if self.path == "/tr64desc.xml":
                    self.answer(f'<root><service><serviceType>{backups.URN}</serviceType><controlURL>/upnp/control/deviceconfig</controlURL></service></root>'.encode())
                elif self.path == "/download?sid=demo":
                    self.server.downloaded = True
                    self.answer(DATA)
                else:
                    self.send_error(404)

            def do_POST(self):
                body=self.rfile.read(int(self.headers["Content-Length"]))
                self.server.body=body
                self.answer(f'<r><NewX_AVM-DE_ConfigFileUrl>{self.server.target}</NewX_AVM-DE_ConfigFileUrl></r>'.encode())

        with HTTPServer(("127.0.0.1",0),Stub) as server:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(pem)
            server.socket = ctx.wrap_socket(server.socket,server_side=True)
            server.target = f"https://127.0.0.1:{server.server_port}/download?sid=demo"
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with patch.object(backups,"PORT",server.server_port):
                    b=dict(BOX,backup_pin=backups.certificate(BOX["host"]))
                    self.assertEqual(backups.export(b,"test","a&b<abc"),DATA)
                    self.assertIn(b"a&amp;b&lt;abc",server.body)
                    for address in ("/download?sid=demo", "https://fritz.box/download?sid=demo",
                                    "http://test:49000/download?sid=demo"):
                        server.target = address
                        self.assertEqual(backups.export(b,"test","secret"),DATA)
                    with HTTPServer(("127.0.0.1",0),Stub) as second:
                        second.socket = ctx.wrap_socket(second.socket,server_side=True)
                        worker = threading.Thread(target=second.serve_forever,daemon=True)
                        worker.start()
                        try:
                            server.target=f"https://fritz.box:{second.server_port}/download?sid=demo"
                            self.assertEqual(backups.export(b,"test","secret"),DATA)
                            self.assertTrue(second.downloaded)
                        finally:
                            second.shutdown()
                            worker.join()
                    other_pem = str(self.root / "other.pem")
                    subprocess.run(["openssl","req","-newkey","rsa:2048","-nodes","-x509","-days","1",
                                    "-subj","/CN=other","-keyout",other_pem,"-out",other_pem],
                                   check=True,stderr=subprocess.PIPE)
                    with HTTPServer(("127.0.0.1",0),Stub) as other:
                        different = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                        different.load_cert_chain(other_pem)
                        other.socket = different.wrap_socket(other.socket,server_side=True)
                        worker = threading.Thread(target=other.serve_forever,daemon=True)
                        worker.start()
                        try:
                            server.target=f"https://127.0.0.1:{other.server_port}/download?sid=demo"
                            with self.assertRaisesRegex(Stop,"Zertifikat"):
                                backups.export(b,"test","secret")
                            self.assertFalse(getattr(other, "downloaded", False))
                        finally:
                            other.shutdown()
                            worker.join()
                    server.target="https://example.org:49443/other"
                    with self.assertRaisesRegex(Stop,"Downloadziel"):
                        backups.export(b,"test","abc")
                    with self.assertRaisesRegex(Stop,"Zertifikat"):
                        backups.export(dict(b,backup_pin="bad"),"test","abc")
            finally:
                server.shutdown()
                thread.join()
