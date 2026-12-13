"""Coinbase matches with heartbeat and REST fallback. Kalshi public print sampler."""

from market import ACTIVE, ASSETS, SPOT, get, number, ts, execution
import threading, time, json, math, urllib.parse
from collections import deque
import copy

INTERVALS = (60, 300, 900, 3600)


def parsebars(raw, g, now):
    bars = {}
    for row in raw:
        t, l, h, o, c, v = row
        l, h, o, c = map(number, (l, h, o, c))
        if t % g or not l <= min(o, c) <= max(o, c) <= h or not 0 <= v < math.inf:
            raise ValueError("bad candle")
        if t <= now:
            bars[t] = [t, l, h, o, c, v]
    if not bars or max(bars) < now - 2 * g:
        raise ValueError("delayed candles")
    return sorted(bars.values())[-180:]


def update_bar(bars, g, t, p, size):
    bucket = int(t // g) * g
    if not bars or bucket > bars[-1][0]:
        bars.append([bucket, p, p, p, p, size])
        del bars[:-180]
    elif bucket == bars[-1][0]:
        b = bars[-1]
        b[1] = min(b[1], p)
        b[2] = max(b[2], p)
        b[4] = p
        # REST volume and latest trades can overlap. Only add on a known local bucket.
        if size is not None and b[5] is not None:
            b[5] += size


def spawn(fn, *args):
    threading.Thread(target=fn, args=args, daemon=True).start()


class Streams:
    def __init__(self):
        self.lock = threading.RLock()
        self.ws = "Starting"
        self.reconnects = 0
        self.calls = 0
        self.data = {
            a: dict(bars={}, ticks=[], prints=[], errors={}, barTime={}, seen=0, gaps=0)
            for a in ASSETS
        }
        self.target = {}
        self.ids = {}
        self.local = {}
        self.queue = deque(maxlen=5000)

    def start(self):
        spawn(self.socket)
        for a in ACTIVE:
            spawn(self.candles, a)
            spawn(self.trades, a)
            spawn(self.fallback, a)

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.data)

    def get(self, path, age):
        with self.lock:
            self.calls += 1
        return get(path, age)

    def tick(self, a, t, p, v, source, now):
        if not -3 <= now - t <= 15:
            return False
        with self.lock:
            z = self.data[a]
            if z["ticks"] and t < z["ticks"][-1][0]:
                return False
            z["ticks"].append([t, p])
            del z["ticks"][:-300]
            z.update(spot=p, spotTime=t, source=source)
            z["errors"].pop("spot", None)
            for g, bars in z["bars"].items():
                stamp = int(t // g) * g
                if bars and bars[-1][0] < stamp:
                    self.local[a, g] = stamp
                update_bar(
                    bars, g, t, p, v if self.local.get((a, g)) == stamp else None
                )
            return True

    def socket(self):
        try:
            from websockets.sync.client import connect
        except ImportError:
            self.ws = "Optional websockets missing · REST"
            return
        while True:
            try:
                with connect(
                    "wss://ws-feed.exchange.coinbase.com",
                    open_timeout=12,
                    close_timeout=3,
                ) as sock:
                    sock.send(
                        json.dumps(
                            dict(
                                type="subscribe",
                                product_ids=[a + "-USD" for a in ACTIVE],
                                channels=["matches", "heartbeat"],
                            )
                        )
                    )
                    while True:
                        x = json.loads(sock.recv(timeout=8))
                        now = time.time()
                        a = x.get("product_id", "").split("-")[0]
                        if a not in ACTIVE:
                            continue
                        t = ts(x["time"])
                        if not -3 <= now - t <= 10:
                            raise ValueError("stale stream")
                        with self.lock:
                            self.data[a]["seen"] = now
                            self.ws = "Coinbase matches"
                        if x["type"] not in ("match", "last_match"):
                            continue
                        seq = int(x["trade_id"])
                        last = self.ids.get(a)
                        if last and seq <= last:
                            continue
                        if last and seq > last + 1:
                            self.data[a]["gaps"] += 1
                        self.ids[a] = seq
                        self.tick(
                            a, t, number(x["price"]), number(x["size"]), "WS", now
                        )
            except Exception as e:
                self.ws = type(e).__name__ + " · REST fallback"
                self.reconnects += 1
                time.sleep(6)

    def fallback(self, a):
        z = self.data[a]
        time.sleep(3)
        while True:
            if time.time() - z.get("spotTime", 0) > 2:
                try:
                    x, t, *_ = self.get(SPOT + a + "-USD/ticker", 20)
                    if (
                        not self.tick(
                            a, ts(x["time"]), number(x["price"]), None, "REST", t
                        )
                        and t - z.get("spotTime", 0) > 15
                    ):
                        raise ValueError("stale ticker")
                    z["errors"].pop("spot", None)
                except Exception as e:
                    z["errors"]["spot"] = str(e)
            time.sleep(2)

    def candles(self, a):
        z = self.data[a]
        while True:
            for g in INTERVALS:
                if time.time() - z["barTime"].get(g, 0) < min(300, g / 2):
                    continue
                try:
                    now = int(time.time())
                    path = (
                        SPOT
                        + a
                        + "-USD/candles?"
                        + urllib.parse.urlencode(
                            dict(granularity=g, start=now - 181 * g, end=now)
                        )
                    )
                    rows, t, *_ = self.get(path, 50)
                    bars = parsebars(rows, g, t)
                    with self.lock:
                        self.local.pop((a, g), None)
                        z["bars"][g] = bars
                        z["barTime"][g] = t
                        z["errors"].pop(str(g), None)
                        if z.get("spotTime", 0) > now:
                            update_bar(bars, g, z["spotTime"], z["spot"], None)
                except Exception as e:
                    z["errors"][str(g)] = str(e)
                time.sleep(0.6)
            time.sleep(5)

    def trades(self, a):
        import fast
        reader=fast.Public()
        z = self.data[a]
        old = None
        ids = set()
        while True:
            ticker = self.target.get(a)
            if ticker:
                if ticker != old:
                    old = ticker
                    ids.clear()
                    with self.lock:
                        z["prints"] = []
                try:
                    self.calls+=1
                    data, now, *_ = reader.read(
                        "markets/trades?"
                        + urllib.parse.urlencode(dict(ticker=ticker, limit=100)),
                        20,
                    )
                    incoming = []
                    for x in data["trades"]:
                        v = execution(x, ticker)
                        if v["id"] not in ids and -2 <= now - v["ts"] <= 60:
                            ids.add(v["id"])
                            incoming.append(v)
                    with self.lock:
                        if self.target.get(a) == ticker:
                            z["prints"] = sorted(
                                z["prints"] + incoming, key=lambda v: -v["ts"]
                            )[:120]
                            self.queue.extend((a, v) for v in reversed(incoming))
                            z["tapeTime"] = now
                            z["errors"].pop("tape", None)
                except Exception as e:
                    z["errors"]["tape"] = str(e)
            time.sleep(1.5 if ticker else 1)
