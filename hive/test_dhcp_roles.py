import unittest
from unittest.mock import Mock, patch
import roles


class DhcpRoles(unittest.TestCase):
    def mode(self, data):
        session = Mock(sid="test")
        session.request.return_value.json.return_value = data
        result = roles.operating_mode(session)
        params = session.request.call_args.kwargs["params"]
        self.assertEqual(params["statusdsldmode"], "connections:status/dsldmode")
        self.assertEqual(params["settingsopmode"], "connections:settings/opmode")
        return result

    def detect(self, mode, enabled="1"):
        with patch("roles.httpx.Client") as client, patch("roles.lookup", return_value=[]), \
             patch("roles.soap", return_value={"NewDHCPServerEnable":enabled,
                 "NewMinAddress":"192.168.10.10","NewMaxAddress":"192.168.10.50"}):
            client.return_value.__enter__.return_value.get.return_value.raise_for_status.return_value.content = b"<root/>"
            return roles.detect({"host":"192.168.10.1","user":"test"}, "test", mode=mode)

    def test_clients(self):
        for key in ("settingsopmode","statusopmode","boxmode"):
            mode = self.mode({key:"opmode_eth_ipclient","statusdsldmode":"dsldmode_bridge"})
            self.assertEqual(mode, "IP-Client")
            result = self.detect(mode)
            self.assertIs(result["dhcp"],False)
            self.assertEqual(result["pool"],"")

    def test_router(self):
        mode = self.mode({"statusdsldmode":"dsldmode_router","settingsopmode":"opmode_pppoe"})
        self.assertIs(self.detect(mode)["dhcp"],True)
        self.assertIs(self.detect(mode,"0")["dhcp"],False)

    def test_conflict(self):
        mode = self.mode({"statusdsldmode":"dsldmode_router","settingsopmode":"opmode_eth_ipclient"})
        self.assertIs(self.detect(mode)["dhcp"],False)

    def test_bridge(self):
        self.assertIs(self.detect(self.mode({"settingsdsldmode":"dsldmode_bridge"}))["dhcp"],False)

    def test_unknown(self):
        self.assertIsNone(self.detect(self.mode({}))["dhcp"])
        self.assertIs(self.detect(self.mode({}),"false")["dhcp"],False)
