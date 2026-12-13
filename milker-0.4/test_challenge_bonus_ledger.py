import tempfile, unittest
from pathlib import Path
from challenge_bonus_ledger import ChallengeLedger


class ChallengeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "ledger.sqlite3"
        self.c = ChallengeLedger(self.path)

    def tearDown(self):
        self.c.close()
        self.temp.cleanup()

    def test_banks_full_balance_awards_once(self):
        for i in range(5):
            self.assertTrue(self.c.entry(f"e{i}", 500))
            self.assertTrue(self.c.settle(f"e{i}", 550))
        s = self.c.state()
        self.assertEqual(
            (
                s["phase"],
                s["reserved_cents"],
                s["active_cents"],
                s["credit_awarded_cents"],
                s["realized_pnl_cents"],
                s["volume_cents"],
            ),
            ("credit", 1250, 2500, 2500, 250, 2500),
        )
        self.assertFalse(self.c.entry("e0", 500))
        self.assertEqual(self.c.state()["credit_awarded_cents"], 2500)

    def test_wait_until_open_positions_close(self):
        for i in range(5):
            self.c.entry(str(i), 500)
            self.c.settle(str(i), 500) if i < 4 else None
        self.assertEqual(self.c.state()["phase"], "initial")
        self.assertEqual(self.c.state()["bonus_pending"], 1)
        self.c.settle("4", 500)
        self.assertEqual(self.c.state()["phase"], "credit")

    def test_affordability_and_idempotency(self):
        with self.assertRaises(ValueError):
            self.c.entry("a", 1000, 1)
        self.c.entry("a", 100, 1)
        self.assertFalse(self.c.entry("a", 100, 1))
        self.assertTrue(self.c.settle("a", 0))
        self.assertFalse(self.c.settle("a", 0))
        self.assertEqual(self.c.state()["active_cents"], 899)

    def test_persistence(self):
        self.c.entry("x", 200, 2)
        self.c.close()
        self.c = ChallengeLedger(self.path)
        self.assertEqual(self.c.state()["volume_cents"], 200)
        self.assertEqual(self.c.state()["committed_cents"], 200)


if __name__ == "__main__":
    unittest.main()
