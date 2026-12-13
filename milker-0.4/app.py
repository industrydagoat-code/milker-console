"""Loopback-only HTTP service. Public market GETs, no account actions."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
import queue, secrets
import mimetypes, os, argparse, sqlite3, time, json, traceback, copy, gzip
from pathlib import Path
from contextlib import closing
from streams import Streams, spawn
from market import Feed, ASSETS, ACTIVE
from paper import Brain, mode, estimate, fresh
from alerts import Radar, Push
from store import Store, backup, unpack

ROOT = Path(__file__).resolve().parent
DEFAULT = Path.home() / ".milker04" / "paper.sqlite"


class Service:
    def __init__(self, path, enabled=False):
        self.path = path
        self.enabled = enabled
        self.stream = Streams()
        self.feed = Feed()
        self.radar = Radar()
        self.push = Push()
        self.board_status={}
        self.started = time.time()
        self.error = ""
        self.snapshot = {}
        self.combo = {}
        self.books = {}
        import legs
        self.leg_tracker=legs.Tracker()
        self.requests=queue.Queue(10)
        self.token=secrets.token_hex(24)
        self.radar.thresholds = sorted(
            float(x) for x in os.getenv("MILKER_TIERS", "100,500,1000").split(",")
        )
        if len(self.radar.thresholds) != 3 or not all(
            0 < x <= 100000000 for x in self.radar.thresholds
        ):
            raise ValueError("three positive thresholds required")
        self.recent = {}
        self.trails = {a: [] for a in ASSETS}

    def begin(self):
        self.db = Store(self.path)
        self.brain = Brain(state=self.db.state(),adaptive=True)
        import desk
        desk.recover_counts(self.brain.s,self.db.c)
        for k,item in self.brain.s.get("directions",{}).get("open",{}).items():
            self.feed.pending[k]=item["end"]+3
        for w in self.brain.s["wallets"]:
            if w["position"]:
                self.feed.pending[w["position"]["ticker"]] = w["position"]["end"]
        for k in self.brain.s["pending"]:
            self.feed.pending[k] = time.time()
        for state in self.brain.s.get("desk",{}).values():
            p=state.get("position")
            if p:self.feed.pending[p["ticker"]]=p["end"]
        for w in self.brain.s["wallets"]:
            for leg in w.get("study",{}).get("legs",[]):
                if "hit" not in leg:self.feed.pending[leg["ticker"]]=leg["end"]
        self.events = self.db.recent("events", 180)
        self.notices = self.db.recent("alerts")
        self.publish(dict(ts=0, quotes={}, health={}, outcomes=[]))

    def publish(self, x):
        t = x["ts"]
        s = self.brain.s
        wallets = copy.deepcopy(s["wallets"])
        for w in wallets:
            w["mode"] = mode(w)
            p = w["position"]
            w["committed"] = p["cost"] + p["fee"] if p else 0
            w["equity"] = w["available"] + w["reserved"]
            if p:
                q = x["quotes"].get(p["a"])
                if p["a"]=="COMBO":q=x.get("comboBooks",{}).get(p["ticker"])
                offer = (
                    estimate(q, p["side"], False)
                    if fresh(q, t) and q["ticker"] == p["ticker"]
                    else None
                )
                w["exit"] = offer
                w["equity"] = w["equity"] + offer[0] - offer[1] if offer else None
            rows = self.db.c.execute(
                "select payload from events where ts>=? and bot=? and action in ('SELL','SETTLE')",
                (t - 86400, w["i"]),
            )
            w["day"] = sum(unpack(r[0])["net"] for r in rows)
        data = dict(
            frame=x, active=ACTIVE,
            paper=self.enabled,
            run=s["run"],
            started=self.started,
            wallets=wallets,
            trails={
                a: [[q["ts"], q["b"], q["s"]] for q in self.trails[a]] for a in ASSETS
            },
            lab={k: v for k, v in s.get("lab", {}).items() if k != "source"},
            shared=s["shared"],
            combo={k:v for k,v in self.combo.items() if k!="all"},
            desk=s.get("desk",{}),
            directions=s.get("directions",{}).get("scores",{}),
            deskLog=s.get("deskLog",[]),
            token=self.token if self.enabled else None,
            events=self.events,
            alerts=self.notices,
            correlation=self.radar.pairs,
            moves=self.radar.summary,
            thresholds=self.radar.thresholds,
            delivery=dict(self.push.status)|self.board_status,
        )
        self.snapshot = copy.deepcopy(data)

    def state(self):
        d = self.snapshot.copy()
        d.update(
            now=time.time(),
            markets=self.stream.snapshot(),
            legData=self.leg_tracker.values,
            ws=self.stream.ws,
            reconnects=self.stream.reconnects,
            requests=self.stream.calls + self.feed.calls + (self.feed.latest.source.calls if self.feed.latest else 0),
            error=self.error,
            bytes=sum(
                p.stat().st_size
                for p in self.path.parent.glob(self.path.name + "*")
                if p.is_file()
            ),
        )
        if self.feed.latest:
            d["latestBook"]=self.feed.latest.current[0]
        for a, z in d["markets"].items():
            q = d.get("frame", {}).get("quotes", {}).get(a)
            z["prints"] = [v for v in z["prints"] if q and v["ticker"] == q["ticker"]]
        return d

    def pulse(self):
        q,error=self.feed.latest.current if self.feed.latest else (None,"Starting")
        reader=self.feed.latest
        return dict(now=time.time(),quote=q,error=error,host=reader.source.fast.host if reader else "",
                    switches=reader.switches if reader else 0,lastProblem=reader.last_problem if reader else "")

    def combo_scan(self):
        import refinement
        while True:
            self.combo=refinement.scan()
            time.sleep(90)

    def quote_combos(self):
        import combinations
        while True:
            listings={}
            for w in self.snapshot.get("wallets",[]):
                pos=w["position"]
                if pos and pos["a"]=="COMBO" and time.time()<pos["end"]:
                    listings[pos["ticker"]]=pos
            for item in (self.combo.get("matches",[])[:2] if len(ACTIVE)>1 else []):
                listings.setdefault(item["ticker"],item)
            books={}
            for k,item in listings.items():
                try:
                    q=combinations.fetch(item)
                    if q:books[k]=q
                except Exception:pass
            self.books=books
            time.sleep(5)

    def cycle(self):
        x = self.feed.frame()
        for a in ASSETS:
            if a not in x["quotes"]:
                self.stream.target.pop(a, None)
                self.trails[a] = [r for r in self.trails[a] if r["end"]>x["ts"]]
        for a, q in x["quotes"].items():
            self.stream.target[a] = q["ticker"]
            self.trails[a] = [
                r for r in self.trails[a] if r["ticker"] == q["ticker"]
            ] + [q]
        with self.stream.lock:
            prints = list(self.stream.queue)
            self.stream.queue.clear()
            spot = {
                a: {k: z.get(k, 0) for k in ("spot", "spotTime")}
                for a, z in self.stream.data.items()
            }
        x["spot"] = spot
        x["comboBooks"]=self.books
        x["cashouts"]=[]
        for w in self.brain.s["wallets"]:
            p=w["position"]
            if p and p["a"]=="COMBO":
                self.feed.pending.setdefault(p["ticker"],p["end"]+3)
        while not self.requests.empty():x["cashouts"].append(self.requests.get_nowait())
        ev, rows = self.db.record(self.brain, x, self.radar, prints, spot, self.enabled)
        self.push.batch(rows)
        self.notices = (list(reversed(rows)) + self.notices)[:100]
        self.events = (list(reversed(ev)) + self.events)[:180]
        self.publish(x)
        self.error = ""

    def run(self, initialized=False):
        if not initialized:
            self.begin()
        if ACTIVE==("BTC",):
            import fast
            self.feed.latest=fast.Latest()
            spawn(self.feed.latest.loop)
        self.stream.start()
        if self.enabled:
            import boards
            try: boards.launch(self)
            except Exception as e:self.board_status["Boards"]=type(e).__name__
            spawn(self.combo_scan)
            spawn(self.quote_combos)
            spawn(self.leg_tracker.loop,self)
        while True:
            t = time.time()
            try:
                self.cycle()
            except Exception as e:
                self.error = type(e).__name__ + " · " + str(e)[:120]
                traceback.print_exc()
                self.brain = Brain(state=self.db.state(),adaptive=True)
            time.sleep(max(0.5, (2 if len(ACTIVE)==1 else 6) - time.time() + t))

    def query(self, path, params):
        with closing(
            sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as c:
            if path == "/evidence":
                t = float(params["ts"][0])
                r = c.execute("select evidence from frames where ts=?", (t,)).fetchone()
                if not r:
                    return {}
                data = unpack(r[0])
                data["prior"] = [
                    unpack(v)["quotes"]
                    for (v,) in c.execute(
                        "select evidence from frames where ts>=? and ts<=? order by ts",
                        (t - 90, t),
                    )
                ]
                return data
            if path == "/records":
                n = int(params.get("after", [0])[0])
                return [
                    unpack(v) | dict(rowid=i)
                    for i, v in c.execute(
                        "select rowid,payload from events where rowid>? order by rowid limit 2000",
                        (n,),
                    )
                ]
            if path == "/experiments":
                return [
                    unpack(v)
                    for (v,) in c.execute(
                        "select payload from experiments order by rowid"
                    )
                ]
            if path == "/notices":
                return [
                    unpack(v)
                    for (v,) in c.execute(
                        "select payload from alerts order by rowid desc limit 2000"
                    )
                ]
        raise ValueError(path)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        s=self.server.service
        host=self.headers.get("Host","")
        if (self.path!="/paper-exit" or not s.enabled or
            host not in ("localhost:"+str(self.server.server_port),"127.0.0.1:"+str(self.server.server_port)) or
            self.headers.get("Sec-Fetch-Site") not in (None,"same-origin") or
            not secrets.compare_digest(self.headers.get("X-Paper",""),s.token)):
            self.send_error(403)
            return
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<1024: raise ValueError()
            r=json.loads(self.rfile.read(size))
            snap=s.snapshot
            i=r["i"]
            if type(i)!=int or not 0<=i<5:raise ValueError()
            w=snap["wallets"][i]
            p=w["position"]
            q=(snap["frame"].get("comboBooks",{}).get(p["ticker"]) if p["a"]=="COMBO" else snap["frame"]["quotes"].get(p["a"]))
            if not fresh(q,time.time()) or not w.get("exit") or p["decision"]!=r["decision"] or p["ticker"]!=r["ticker"] or r["floor"]!=w["exit"][0]-w["exit"][1]:raise ValueError()
            s.requests.put_nowait(dict(i=i,decision=p["decision"],ticker=p["ticker"],floor=r["floor"],until=time.time()+15))
        except (ValueError,KeyError,TypeError,queue.Full):
            self.send_error(409)
            return
        self.send_response(202)
        self.end_headers()

    def do_GET(self):
        if (
            self.headers.get("Host")
            not in (
                "127.0.0.1:" + str(self.server.server_port),
                "localhost:" + str(self.server.server_port),
            )
            or self.headers.get("Sec-Fetch-Site") == "cross-site"
        ):
            self.send_error(403)
            return
        path = urlsplit(self.path)
        p = path.path
        try:
            if p in (
                "/state",
                "/combos",
                "/legs",
                "/pulse",
                "/health",
                "/records",
                "/evidence",
                "/notices",
                "/experiments",
            ):
                s = self.server.service
                if p=="/legs":
                    k=parse_qs(path.query)["ticker"][0]
                    items=next((x["legs"] for x in s.combo.get("all",[]) if x["ticker"]==k),None)
                    if not items or len(items)>32:raise ValueError("Unavailable")
                    s.leg_tracker.select(items)
                data = (
                    s.state()
                    if p == "/state"
                    else s.pulse() if p=="/pulse"
                    else s.leg_tracker.values if p=="/legs"
                    else s.combo if p=="/combos"
                    else s.snapshot.get("frame", {})
                    if p == "/health"
                    else s.query(p, parse_qs(path.query))
                )
                body = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
                mime = "application/json"
            else:
                f = {
                    "/": "web/index.html",
                    "/voice.js": "web/voice.js",
                    "/home.js": "web/home.js",
                    "/ui.js": "web/ui.js",
                    "/style.css": "web/style.css",
                    "/charts.js": "web/charts.js",
                    "/archive": "history/v03.html",
                    "/runs": "history/legacy.json",
                    "/studies": "history/btc03.json",
                    "/comparison": "evidence/comparison.json",
                    "/historical": "evidence/historical.json",
                    "/trial": "evidence/forward.json",
                    "/mascot.svg": "web/mascot.svg",
                }.get(p)
                if not f:
                    raise ValueError(p)
                body = (ROOT / f).read_bytes()
                mime = mimetypes.guess_type(f)[0]
        except (ValueError, KeyError, OSError, sqlite3.Error):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; img-src 'self' data:; object-src 'none'",
        )
        if "gzip" in self.headers.get("Accept-Encoding", ""):
            body = gzip.compress(body, 1)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionError, BrokenPipeError):
            pass


def main():
    import fcntl

    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--paper", action="store_true")
    parser.add_argument("--db", type=Path, default=DEFAULT)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--backup", type=Path)
    args = parser.parse_args()
    if args.backup:
        return backup(args.db, args.backup)
    args.db.parent.mkdir(exist_ok=True, parents=True)
    lock = open(str(args.db) + ".lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    db = Store(args.db)
    db.c.close()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    srv.service = Service(args.db, args.paper)
    spawn(srv.service.run)
    print(
        "http://127.0.0.1:%s" % args.port,
        "PAPER" if args.paper else "READ ONLY",
        flush=True,
    )
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
