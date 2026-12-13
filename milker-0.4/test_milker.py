"""Isolated, generated unit fixtures. Never fed into market reports."""

import json, tempfile, unittest, urllib.request, urllib.error, math
from pathlib import Path
from market import ASSETS, parsebook, execution, validate, settled, ts, mills
from paper import Brain, mode, wallet, charge, release, estimate, features, fresh, fee
from alerts import Radar, dollars, quiet
from streams import Streams, parsebars, update_bar
from store import Store, backup
from app import Service, ThreadingHTTPServer, Handler, spawn, ROOT
from challenge_bonus_ledger import ChallengeLedger
from benchmark import historical


def quote(t=1100, b=400, a="BTC", end=1800):
    return dict(
        ts=t,
        a=a,
        b=b,
        s=b + 10,
        end=end,
        ticker="KX" + a + "15M-T" + str(end),
        y=[[b, 10]],
        n=[[990 - b, 12]],
        fee=True,
    )


def frame(t, b=400):
    return dict(ts=t, quotes={"BTC": quote(t, b)}, outcomes=[], health={})


def ready():
    z = Brain()
    for t in range(1100, 1160, 10):
        z.step(frame(t))
    return z


class Cases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "ledger"

    def tearDown(self):
        self.tmp.cleanup()

    def test_all_series(self):
        for a in ASSETS:
            ms = json.loads((ROOT / "history" / (a + "markets")).read_text())["markets"]
            validate(a, ms[0])
            with self.assertRaises(ValueError):
                validate("XRP" if a == "BTC" else "BTC", ms[0])

    def test_stale_expired(self):
        self.assertTrue(fresh(quote(), 1100))
        self.assertFalse(fresh(quote(), 1120))
        self.assertFalse(fresh(quote(1800), 1800))
        self.assertFalse(fresh(quote(), 1099))

    def test_book(self):
        with self.assertRaises(ValueError):
            parsebook(
                {"orderbook_fp": {"yes_dollars": [[0.7, 20]], "no_dollars": [[0.4, 1]]}}
            )
        with self.assertRaises(ValueError):
            mills("0.0001")
        self.assertEqual(mills("0.0040"), 4)

    def test_settle(self):
        m = json.loads((ROOT / "history/BTCmarkets").read_text())["markets"][0]
        t = ts(m["settlement_ts"])
        self.assertFalse(settled(m, m["ticker"], t - 1))
        self.assertFalse(settled(m, "invalid", t))
        self.assertFalse(settled(m | {"status": "closed"}, m["ticker"], t))
        self.assertTrue(settled(m, m["ticker"], t))

    def test_bars(self):
        rows = parsebars([[960, 5, 7, 6, 6, 2]], 60, 980)
        update_bar(rows, 60, 984, 8, 3)
        self.assertEqual(rows[-1], [960, 5, 8, 6, 8, 5])
        update_bar(rows, 60, 1090, 9, 2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[-1][0], 1080)
        with self.assertRaises(ValueError):
            parsebars(rows, 60, 2000)
        with self.assertRaises(ValueError):
            parsebars([[960, 7, 5, 6, 6, 2]], 60, 980)

    def test_websocket(self):
        s = Streams()
        self.assertFalse(s.tick("ETH", 70, 10, 2, "WS", 100))
        self.assertTrue(s.tick("ETH", 99, 10, 2, "WS", 100))
        self.assertFalse(s.tick("ETH", 98, 11, 2, "WS", 100))
        self.assertNotIn("spot", s.data["BTC"])

    def test_tape_and_dedup(self):
        raw = dict(
            ticker="test",
            trade_id="one",
            taker_outcome_side="no",
            no_price_dollars=".2",
            count_fp="5000",
            created_time="1970-01-01T00:18:20Z",
        )
        p = execution(raw, "test")
        self.assertEqual(dollars(p), 1000)
        self.assertEqual(p["outcome_side"], "no")
        self.assertEqual(p["book_side"], "ask")
        self.assertEqual(p["notional"], 1000)
        book_side_print = execution(
            {
                "ticker": "test",
                "trade_id": "two",
                "taker_book_side": "bid",
                "yes_price_dollars": ".4",
                "count_fp": "3",
                "created_time": "1970-01-01T00:18:20Z",
            },
            "test",
        )
        self.assertEqual(book_side_print["outcome_side"], "yes")
        self.assertEqual(book_side_print["side"], 0)
        self.assertEqual(book_side_print["notional"], 1.2)
        with self.assertRaises(ValueError):
            execution(
                raw | {"taker_book_side": "sideways"},
                "test",
            )
        with self.assertRaises(ValueError):
            execution(
                raw | {"taker_book_side": "bid"},
                "test",
            )
        with self.assertRaises(ValueError):
            execution(raw, "different")
        store = Store(self.path)
        r = Radar()
        b = Brain()
        for t, n in [(1100, 1), (1120, 0)]:
            _, alerts = store.record(
                b, frame(t), r, [("BTC", p), ("BTC", p)], {"BTC": {}}, True
            )
            flags = [x for x in alerts if "observed" in x["text"]]
            self.assertEqual(len(flags), n)
            if flags:
                self.assertEqual(flags[0]["priority"], 3)
        self.assertEqual(r.history["BTC"][0], 1000)
        self.assertEqual(len(r.history["BTC"]), 1)
        store.c.close()

    def test_quiet(self):
        self.assertTrue(quiet(1, 23, 4))
        self.assertFalse(quiet(5, 23, 4))
        self.assertFalse(quiet(1, 1, 1))

    def test_fee_cost(self):
        for x in range(1, 100):
            self.assertEqual(fee(x), math.ceil(7 * x * (100 - x) / 10000))
        q = quote(b=403)
        self.assertEqual(estimate(q, 0, True), (43, 2))
        self.assertEqual(estimate(q, 0, False), (39, 2))
        self.assertEqual(estimate(q, 1, True), (61, 2))
        self.assertEqual(estimate(q, 1, False), (57, 2))
        self.assertIsNone(estimate(q | {"fee": False}, 0, True))
        self.assertIsNone(estimate(q | {"y": [[403, 0.99]]}, 1, True))

    def test_entry(self):
        z = ready()
        f = frame(1160, 460)
        e = z.step(f)
        self.assertTrue(any(x["action"] == "BUY" for x in e))
        w = z.s["wallets"]
        self.assertIsNotNone(w[0]["position"])
        self.assertIsNone(w[2]["position"])
        self.assertEqual(w[2]["available"], 1000)
        self.assertEqual(z.step(f), [])
        self.assertEqual(w[4]["volume"], 48)
        z.step(frame(1170, 640))
        self.assertEqual(w[0]["available"], 1011)

    def test_causality_and_ownership(self):
        z = ready()
        z.step(frame(1160, 460))
        p = z.s["wallets"][0]["position"]
        out = dict(ticker=p["ticker"], at=1801, seen=1805, side=1)
        z.step(dict(ts=1802, quotes={}, outcomes=[out]))
        self.assertFalse(z.s["shared"])
        z.step(dict(ts=1805, quotes={}, outcomes=[out]))
        self.assertEqual(z.s["wallets"][0]["available"], 950)
        self.assertEqual(z.s["wallets"][0]["memory"][p["key"]], [0, 1])
        self.assertFalse(z.s["wallets"][2]["memory"])
        self.assertEqual(
            z.step(dict(ts=1806, quotes={}, outcomes=[out]))[0]["action"], "SKIP"
        )

    def test_recovery(self):
        for i, label in enumerate(
            [
                "Combo recovery",
                "Momentum scalp",
                "Reversal scalp",
                "Combo recovery",
                "Volume mission",
            ]
        ):
            w = wallet(i)
            w["available"] = 800
            self.assertEqual(mode(w), label)
            w["available"] = 0
            self.assertEqual(mode(w), "Stopped")
        z = ready()
        for w in z.s["wallets"]:
            w["available"] = 800
        z.step(frame(1160, 460))
        self.assertIsNone(z.s["wallets"][0]["position"])
        self.assertIsNone(z.s["wallets"][3]["position"])
        self.assertEqual(z.s["wallets"][1]["position"]["mode"], "Momentum scalp")
        z.step(frame(1170, 430))
        self.assertEqual(z.s["wallets"][2]["position"]["mode"], "Reversal scalp")

    def test_rollback(self):
        q = quote(1160, 470)
        f = features([quote(t, 680) for t in range(1100, 1160, 10)], q)
        self.assertEqual(f["rollback"], [True, False])
        self.assertFalse(features([quote(1100, 680)], q))

    def test_challenge(self):
        w = wallet(4)
        for j in range(50):
            charge(w, 50, 1)
            w["position"] = {"cost": 50, "fee": 1}
            with self.assertRaises(ValueError):
                charge(w, 50, 1)
            _, b = release(w, 50, 1)
            self.assertEqual(b, j == 49)
        self.assertEqual(
            [w[k] for k in ("available", "credit", "reserved", "volume")],
            [2500, 2500, 900, 2500],
        )
        charge(w, 50, 1)
        w["position"] = {"cost": 50, "fee": 1}
        self.assertEqual(release(w, 100, 0), (49, False))
        self.assertEqual(w["reserved"], 949)
        self.assertEqual(w["available"], 2500)

    def test_fractional(self):
        l = ChallengeLedger(self.path)
        for x in [1.5, "1", True, -1]:
            with self.assertRaises(ValueError):
                charge(wallet(0), x, 1)
            with self.assertRaises(ValueError):
                l.entry("x", x)
            with self.assertRaises(ValueError):
                l.settle("x", x)
        l.close()

    def test_recovery_db(self):
        d = Store(self.path)
        z = ready()
        f = frame(1160, 460)
        d.record(z, f, Radar(), [], {"BTC": {}})
        dest = self.path.with_suffix(".backup")
        backup(self.path, dest)
        with self.assertRaises(FileExistsError):
            backup(self.path, dest)
        d.c.close()
        for p in [self.path, dest]:
            d = Store(p)
            r = Brain(state=d.state())
            self.assertEqual(r.s, z.s)
            self.assertTrue(r.s["wallets"][0]["position"])
            r.step(frame(1170, 640))
            self.assertIsNone(r.s["wallets"][0]["position"])
            d.c.close()

    def test_migration(self):
        d = Store(self.path)
        d.c.execute("pragma user_version=1")
        d.c.close()
        d = Store(self.path)
        self.assertEqual(d.c.execute("pragma user_version").fetchone()[0], 2)
        d.c.close()
        self.assertTrue(list(self.path.parent.glob("*.before2-*")))
        l = ChallengeLedger(self.path.parent / "legacy")
        l.close()
        with self.assertRaises(ValueError):
            Store(self.path.parent / "legacy")

    def test_history_coverage(self):
        frames, w, e = historical()
        self.assertEqual(len(w), 100)
        self.assertTrue(all(len(c) == 4 and min(c.values()) > 0 for c in w.values()))
        self.assertTrue(
            all(
                q["ts"] < q["end"] and not q.get("fee")
                for f in frames
                for q in f["quotes"].values()
            )
        )

    def test_transport(self):
        for name in ["market.py", "paper.py", "streams.py", "app.py"]:
            source = (ROOT / name).read_text()
            for path in [
                "/portfolio",
                "/orders",
                "/account",
                "signed_headers",
                "PRIVATE KEY",
            ]:
                self.assertNotIn(path, source)
        s = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        s.service = Service(self.path)
        s.service.begin()
        spawn(s.serve_forever)
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            url = "http://127.0.0.1:" + str(s.server_port) + "/state"
            with op.open(url) as r:
                self.assertFalse(json.load(r)["paper"])
            for req in [
                urllib.request.Request(url, headers={"Host": "wrong"}),
                urllib.request.Request(url, data=b"test"),
            ]:
                with self.assertRaises(urllib.error.HTTPError):
                    op.open(req)
        finally:
            s.shutdown()
            s.server_close()
            s.service.db.c.close()


if __name__ == "__main__":
    unittest.main()
