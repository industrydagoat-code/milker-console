"""Only observed prints produce stake alerts. Outbound routes opt in by environment."""

import statistics, time, os, json, urllib.request, re, queue, threading
from collections import deque
import delivery
from market import ACTIVE
from paper import ASSETS, mid, fresh, ask


def dollars(v):
    return round(v["p"] * v["q"] / 1000, 6)


def quiet(h, start, end):
    return start <= h < end if start <= end else h >= start or h < end


def correlations(series):
    if len(series) < 6:
        return {}
    out = {}
    for i, a in enumerate(ASSETS):
        for b in list(ASSETS)[i + 1 :]:
            try:
                out[a + "/" + b] = round(
                    statistics.correlation(
                        [x[a] for x in series], [x[b] for x in series]
                    ),
                    3,
                )
            except statistics.StatisticsError:
                pass
    return out


class Radar:
    def __init__(self):
        self.thresholds = [100, 500, 1000]
        self.last = {}
        self.history = {a: deque(maxlen=500) for a in ASSETS}
        self.returns = deque(maxlen=60)
        self.baseline = {}
        self.pairs = {}
        self.summary = {}

    def scan(self, frame, trails, prints, spots):
        t = frame["ts"]
        rows = []
        moves = {}

        def add(a, kind, msg, evidence, priority=2, cool=45):
            key = (a, kind)
            if t - self.last.get(key, -10000) >= cool:
                rows.append(
                    dict(
                        a=a,
                        kind=kind,
                        text=msg,
                        ts=t,
                        evidence=evidence,
                        priority=priority,
                    )
                )
                self.last[key] = t

        for a, v in prints:
            if not 0 <= t - v["ts"] <= 70:
                continue
            amount = dollars(v)
            h = self.history[a]
            cutoff = sorted(h)[int(len(h) * 0.99)] if len(h) >= 100 else None
            tier = max([x for x in self.thresholds if amount >= x] or [0])
            if tier or (cutoff and amount > cutoff and amount >= 20):
                tag = ("≥$%g" % tier if tier else "Top 1%") + (
                    " · low price" if v["p"] <= 200 else ""
                )
                add(
                    a,
                    tag,
                    ("DOWN" if v["side"] else "UP") + " $%.2f observed" % amount,
                    v | dict(prior99=cutoff),
                    3 if tier >= self.thresholds[-1] else 2,
                    8,
                )
            h.append(amount)
        for a in ACTIVE:
            q = frame["quotes"].get(a)
            if not fresh(q, t):
                add(
                    a,
                    "Feed",
                    "No fresh two-sided book",
                    frame.get("health", {}).get(a, {}),
                    3,
                    120,
                )
                continue
            seq = [
                x
                for x in trails[a]
                if x["ticker"] == q["ticker"] and 0 < t - x["ts"] <= 90
            ]
            if min(q["n"][0][1], q["y"][0][1]) < 1:
                add(a, "Thin", "Less than one at best", q)
            if q["s"] - q["b"] > 30:
                add(a, "Spread", "Width above 3¢", q)
            if seq:
                prev = seq[-1]
                delta = mid(q) - mid(prev)
                if prev["s"] - prev["b"] - (q["s"] - q["b"]) >= 20:
                    add(a, "Tightening", "Spread shrank ≥2¢", [prev, q])
                if abs(delta) >= 50:
                    add(
                        a,
                        "Velocity",
                        "%+.1f¢ since last book" % (delta / 10),
                        [prev, q],
                    )
                if (
                    len(seq) > 1
                    and (mid(prev) - mid(seq[0])) * delta < 0
                    and abs(delta) >= 30
                ):
                    add(a, "Reversal", "Contract changed direction", [seq[0], prev, q])
                for d in (0, 1):
                    peak = max(seq, key=lambda x: ask(x, d))
                    if ask(peak, d) - ask(q, d) >= 150:
                        add(
                            a,
                            "Rollback",
                            ("DOWN" if d else "UP") + " ask fell ≥15¢",
                            [peak, q],
                            3,
                        )
            if q["end"] - t < 180:
                add(
                    a,
                    "Final minute" if q["end"] - t < 60 else "Endgame",
                    "%ds to close" % (q["end"] - t),
                    q,
                    2,
                    180,
                )
            z = spots[a]
            if 0 <= t - z.get("spotTime", 0) <= 10:
                p = z["spot"]
                old = self.baseline.get(a)
                if old and 0 < t - old[0] <= 15:
                    moves[a] = round((p / old[1] - 1) * 10000, 3)
                self.baseline[a] = (t, p)
        if len(moves) == 4:
            self.returns.append(moves)
            self.pairs = correlations(self.returns)
            a = max(moves, key=moves.get)
            b = min(moves, key=moves.get)
            if moves[a] - moves[b] > 10:
                add(
                    a,
                    "Divergence",
                    "vs " + b + " · %.1f bp range" % (moves[a] - moves[b]),
                    moves,
                    2,
                )
        self.summary = moves
        return rows


def routes():
    out = {}
    token = os.getenv("MILKER_TELEGRAM_TOKEN")
    chat = os.getenv("MILKER_CHAT")
    if token and chat and re.fullmatch(r"[\w:-]+", token):
        out["Telegram"] = (
            "https://api.telegram.org/bot" + token + "/sendMessage",
            {"chat_id": chat},
            "text",
        )
    url = os.getenv("MILKER_DISCORD", "")
    if re.fullmatch(r"https://discord.com/api/webhooks/\d+/[\w-]+", url):
        out["Discord"] = (url, {}, "content")
    return out


def important(state,frame,rows):
    # One final-minute reminder per closing time, one major print per asset per round.
    t=frame["ts"]
    seen=state.setdefault("headsup",{})
    for k in list(seen):
        if seen[k]<=t:del seen[k]
    extra=[]
    for a,q in frame["quotes"].items():
        if not fresh(q,t) or not 0<q["end"]-t<=60:continue
        k="end"+str(q["end"])
        if k not in seen:
            seen[k]=q["end"]
            extra.append(dict(a=a,ts=t,kind="FINAL",priority=3,words=["ROUND","FINAL"],
                text=f'Round closing · {int(q["end"]-t)} seconds left',evidence=dict(end=q["end"])))
    for r in rows:
        if r["kind"]=="Velocity" and r["a"] in ACTIVE:
            a=r["a"];q=frame["quotes"].get(a)
            if not fresh(q,t):continue
            prev,last=r["evidence"]
            if last["ticker"]!=q["ticker"] or not 0<last["ts"]-prev["ts"]<=12:continue
            delta=mid(last)-mid(prev)
            if abs(delta)>=50:
                extra.append(dict(r,kind="MOVE",words=[a,"MOVE","UP" if delta>0 else "DOWN"],
                                  text=f"UP midpoint {delta/10:+.1f}¢ since prior book"))
            continue
        if not r["kind"].startswith("≥$") or r["priority"]<3:continue
        a=r["a"];v=r["evidence"];q=frame["quotes"].get(a)
        if not fresh(q,t) or v.get("ticker")!=q["ticker"] or not 0<=t-v["ts"]<=12:continue
        k="large"+a
        if k in seen:continue
        seen[k]=q["end"]
        extra.append(dict(r,kind="MAJOR",words=[a,"MAJOR","DOWN" if v["side"] else "UP"]))
    return extra

class Push:
    def __init__(self):
        self.routes=routes()
        self.mode=os.getenv("MILKER_ROUTING","quiet")
        self.status={k:"Configured · untested" for k in self.routes}
        self.status["Push policy"]=self.mode
        self.seen={}
        self.queues={k:queue.Queue(64) for k in self.routes}
        if self.mode=="calls":
            for name in self.routes:
                threading.Thread(target=self.worker,args=(name,),daemon=True).start()

    def submit(self,r):
        self.batch([r])

    def batch(self,rows):
        if not self.routes or self.mode!="calls":return
        h=time.gmtime().tm_hour
        if quiet(h,int(os.getenv("MILKER_QUIET_FROM","0")),int(os.getenv("MILKER_QUIET_TO","0"))):return
        t=time.monotonic()
        self.seen={k:v for k,v in self.seen.items() if t<v}
        calls=[]
        for r in rows:
            kind=r["kind"]
            if not r.get("words") or kind not in ("SCOUT","BUY","CAUTION","EXIT","REVERSAL","SETTLED","WARNING","PROFIT","MAJOR","FINAL"):continue
            if r["priority"]<int(os.getenv("MILKER_PRIORITY","2")):continue
            key=(r["a"],kind,r.get("ts"),tuple(r["words"]),r["text"])
            if key in self.seen:continue
            self.seen[key]=t+1800
            label="TAKE PROFIT · EXIT" if "TAKE" in r["words"] else kind
            if "track" in r:
                left=r["remaining"]
                label+=" "+r["words"][-1]+f" · {r['ask']:g}¢ ask · {left//60}:{left%60:02d} left at signal"
                label+="\nDirection history "+r["track"]+"\n"
            calls.append(("Round" if kind=="FINAL" else r["a"])+" · "+label+" · "+r["text"])
        if not calls:return
        text="MILKER · PAPER ONLY · "+"BTC 15m"+"\n"+"\n".join(calls)
        for name,q in self.queues.items():
            if q.full():
                self.status[name]="Backlog full · dropped old batch"
                try:q.get_nowait()
                except queue.Empty:pass
            q.put_nowait((t,text))

    def worker(self,name):
        while True:
            ts,msg=self.queues[name].get()
            if time.monotonic()-ts>20:
                self.status[name]="Skipped stale delivery"
                continue
            try:self.status[name]=delivery.send(name,self.routes[name],msg)
            except Exception as e:self.status[name]=delivery.error(e)
            time.sleep(1)
