import importlib.util, unittest, tempfile, secrets
from pathlib import Path
from lab import analyze, initial, step
from benchmark import historical
from store import Store
from protect import archive
from test_milker import ready, frame
from alerts import Radar
from app import Service
from unittest.mock import patch


class Extended(unittest.TestCase):
    @unittest.skipUnless(
        importlib.util.find_spec("cryptography"), "requires cryptography"
    )
    def test_encrypted_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "first.sqlite"
            db = Store(base)
            z = ready()
            db.record(z, frame(1160, 460), Radar(), [], {"BTC": {}})
            dest = base.with_suffix(".qcm")
            restore = base.with_suffix(".restored")
            pw = secrets.token_hex(24)
            archive(base, dest, pw)
            self.assertNotIn(b"SQLite format 3", dest.read_bytes())
            with self.assertRaises(ValueError):
                archive(dest, restore, "BAD", True)
            self.assertFalse(restore.exists())
            archive(dest, restore, pw, True)
            restored = Store(restore)
            self.assertEqual(restored.state(), db.state())
            restored.c.close()
            db.c.close()

    def test_pending_no_leak(self):
        z = ready()
        x = frame(1160, 460)
        s = initial()
        step(s, x, z.step(x))
        self.assertFalse(s["source"])
        self.assertTrue(s["waiting"])
        end = dict(
            ts=1802,
            quotes={},
            outcomes=[
                dict(ticker=x["quotes"]["BTC"]["ticker"], seen=1802, at=1801, side=1)
            ],
        )
        results = step(s, end, z.step(end))
        self.assertEqual(len(results), len([w for w in z.s["wallets"] if w["shadow"]]))
        self.assertTrue(all(not c["peers"] for r in results for c in r["choices"]))

    def test_experiment(self):
        f, w, e = historical()
        test = analyze(f)
        self.assertEqual([r["n"] for r in test["counts"]], [100, 100, 0, 0, 100])
        self.assertTrue(all(t["ts"] < t["resolved"] for t in test["comparisons"]))
        self.assertFalse(test["waiting"])

    def test_restart_service(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "first.sqlite"
            s = Service(base, True)
            s.begin()
            for t in range(1100, 1170, 10):
                with patch.object(
                    s.feed, "frame", return_value=frame(t, 460 if t == 1160 else 400)
                ):
                    s.cycle()
            s.db.c.close()
            other = Service(base, True)
            other.begin()
            self.assertEqual(other.brain.s, s.brain.s)
            self.assertTrue(other.feed.pending)
            with patch.object(other.feed, "frame", return_value=frame(1170, 640)):
                other.cycle()
            self.assertFalse(other.brain.s["wallets"][0]["position"])
            self.assertEqual(other.brain.s["wallets"][0]["available"], 1000)
            self.assertEqual(other.brain.s["wallets"][1]["available"], 1011)
            other.db.c.close()
