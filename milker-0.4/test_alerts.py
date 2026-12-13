"""No external messages. The HTTP handler is replaced by an in-process test double."""

import os, unittest
from unittest.mock import patch
from alerts import Push, routes, Radar
from test_milker import frame
from market import ASSETS


class Notifications(unittest.TestCase):
    def test_disabled(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(routes())

    def test_external_format_and_quiet(self):
        env = {
            "MILKER_ROUTING":"calls",
            "MILKER_CHAT": "unit-recipient",
            "MILKER_TELEGRAM_TOKEN": "unit:only",
            "MILKER_DISCORD": "https://discord.com/api/webhooks/123/unit-test",
        }
        with (
            patch.dict(os.environ, env, clear=True),
            patch("alerts.threading.Thread"),
            patch("alerts.urllib.request.urlopen") as http,
            patch("alerts.time.sleep", side_effect=StopIteration),
        ):
            p = Push()
            msg = dict(priority=2, a="ETH", text="Observation", kind="BUY",words=["ETH","BUY","UP"])
            p.submit(msg | {"priority":1})
            self.assertTrue(p.queues["Telegram"].empty())
            p.submit(msg | {"priority": 3})
            self.assertEqual(p.queues["Telegram"].qsize(), 1)
            http.return_value.__enter__.return_value.status = 200
            for name in p.routes:
                with self.assertRaises(StopIteration):
                    p.worker(name)
            self.assertEqual(http.call_count, 2)
            for c in http.call_args_list:
                req = c.args[0]
                self.assertIn(b"PAPER ONLY", req.data)
                self.assertIn(b"Observation", req.data)

    def test_confined_routes(self):
        with patch.dict(
            os.environ,
            {"MILKER_DISCORD": "https://example.com/api/webhooks/123/unit-test"},
            clear=True,
        ):
            self.assertFalse(routes())

    def test_dedup(self):
        r = Radar()
        trails = {a: [] for a in ASSETS}
        a = r.scan(frame(1100), trails, [], {"BTC": {}})
        b = r.scan(frame(1101), trails, [], {"BTC": {}})
        self.assertEqual(len(a), 3)
        self.assertFalse(b)
