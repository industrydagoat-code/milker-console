"""Deterministic bounded paper experiments. All wallet values in whole US cents."""

import uuid, refinement
from market import ASSETS, ACTIVE

NAMES = ["Thing 1", "Thing 2", "Thing 3", "Thing 4", "$10 Challenge"]
NORMAL = ["Trend", "Momentum", "Reversal", "Depth pressure", "Low spread"]
RECOVERY = [
    "Combo recovery",
    "Momentum scalp",
    "Reversal scalp",
    "Combo recovery",
    "Volume mission",
]
VERSION = "M1.0"


def wallet(i):
    return dict(
        i=i,
        name=NAMES[i],
        available=1000,
        reserved=0,
        credit=0,
        volume=0,
        position=None,
        pnl=0,
        fees=0,
        turnover=0,
        wins=0,
        losses=0,
        trades=0,
        stageNet=0,
        memory={},
        last="Waiting for evidence",
        asset="",
        version=VERSION,
        cool=0,
        window=0,
        buys=0,
        shadow=0,
        peak=1000,
        drawdown=0,
    )


def mode(w):
    i = w["i"]
    if not w["available"] and not w["position"]:
        return "Stopped"
    if i == 4:
        return "Credit stage" if w["credit"] else "Volume mission"
    if w.get("role"):return w["role"]
    return RECOVERY[i] if w["available"] <= 800 else NORMAL[i]


def cents(*values):
    if any(type(x) != int or x < 0 for x in values):
        raise ValueError("nonnegative integer cents required")


def charge(w, cost, fee):
    cents(cost, fee)
    if cost == 0 or cost + fee > w["available"] or w["position"]:
        raise ValueError("entry blocked")
    w["available"] -= cost + fee
    w["fees"] += fee
    w["turnover"] += cost
    if w["i"] == 4 and not w["credit"]:
        w["volume"] += cost


def release(w, payout, fee):
    cents(payout, fee)
    p = w["position"]
    if not p or fee > payout:
        raise ValueError("invalid exit")
    net = payout - fee - p["cost"] - p["fee"]
    w["available"] += payout - fee
    w["fees"] += fee
    w["position"] = None
    w["pnl"] += net
    w["stageNet"] += net
    w["trades"] += 1
    w["wins"] += int(net > 0)
    w["losses"] += int(net < 0)
    w["peak"] = max(w["peak"], 1000 + w["pnl"])
    w["drawdown"] = max(w["drawdown"], w["peak"] - 1000 - w["pnl"])
    unlock = False
    if w["i"] == 4:
        if not w["credit"] and w["volume"] >= 2500:
            w["reserved"] += w["available"]
            w["available"] = w["credit"] = 2500
            w["stageNet"] = 0
            unlock = True
        elif w["credit"] and net > 0:
            w["available"] -= net
            w["reserved"] += net
    assert w["available"] + w["reserved"] == 1000 + w["credit"] + w["pnl"]
    return net, unlock


def bid(q, d):
    return 1000 - q["s"] if d else q["b"]


def ask(q, d):
    return 1000 - bid(q, 1 - d)


def fee(price):  # ceil(7*p*(1-p)) in cents for one unit at stressed price
    return (7 * price * (100 - price) + 9999) // 10000


def estimate(q, d, entry):
    if not q.get("fee"):
        return None
    levels = q.get("n" if d == int(not entry) else "y")  # YES entry consumes NO bids
    if not levels or levels[0][1] < 1:
        return None
    price = (ask(q, d) + 9) // 10 + 1 if entry else bid(q, d) // 10 - 1
    return (price, fee(price)) if 1 < price < 100 else None


def fresh(q, t):
    return (
        q
        and 0 <= t - q["ts"] <= 10
        and t - q["ts"] + max(0, q.get("lag", 0)) <= 12
        and q["end"] - 900 <= t < q["end"]
        and 0 < q["b"] < q["s"] < 1000
    )


def mid(q):
    return (q["b"] + q["s"]) / 2


def features(seq, q):
    t = q["ts"]
    h = [x for x in seq if t - 90 <= x["ts"] < t and x["ticker"] == q["ticker"]]
    if not h:
        return {}
    prev = h[-1]
    base = min(h, key=lambda x: abs(t - x["ts"] - 60))
    gap = 61 if q.get("historical") else 18
    if (
        t - base["ts"] < 40
        or max(y["ts"] - x["ts"] for x, y in zip(h, h[1:] + [q])) > gap
    ):
        return {}
    move = mid(q) - mid(base)
    short = mid(q) - mid(prev)
    return dict(
        move=move,
        short=short,
        rollback=[max(ask(x, d) for x in h) - ask(q, d) >= 150 for d in (0, 1)],
        previous=mid(prev) - mid(base),
        spread=q["s"] - q["b"],
    )


def candidate(w, q, f, t, learn=True):
    if not f:
        return "Need contiguous history"
    if q["end"] - t < 30:
        return "Expiry lock"
    if f["spread"] > 30:
        return "Wide spread"
    i = w["i"]
    move = f["move"]
    impulse = f["short"]
    score = abs(move)
    d = int(move < 0)
    if i == 1:
        if abs(impulse) < 10 or move * impulse <= 0:
            return "No burst"
        score += abs(impulse)
    elif i == 2:
        if abs(f["previous"]) < 30 or abs(impulse) < 10 or f["previous"] * impulse >= 0:
            return "No reversal"
        d = int(impulse < 0)
        score = abs(f["previous"]) + abs(impulse)
    elif i == 3:
        if not q.get("y") or not q.get("n"):
            return "Missing depth"
        y, n = [sum(p[1] for p in q[k]) for k in ("y", "n")]
        imbalance = (y - n) / (y + n)
        if imbalance * move <= 0 or abs(imbalance) < 0.14:
            return "No depth confirmation"
        score += abs(imbalance) * 100
    elif i == 4:
        score -= f["spread"]
    if score < 30:
        return "Weak move"
    if f["rollback"][d]:
        return "90s rollback"
    if not 30 <= ask(q, d) <= 890:
        return "Price guard"
    key = q["a"] + str(d) + " " + mode(w)
    wins, n = w["memory"].get(key, [0, 0])
    adj = (wins / n - 0.5) * 20 if n >= 10 and learn else 0
    return dict(
        a=q["a"],
        side=d,
        key=key,
        score=score + adj,
        base=score,
        prior=[wins, n],
        features=f,
    )


class Brain:
    def __init__(self, policy="auto", state=None, adaptive=False):
        self.adaptive=adaptive
        self.s = state or dict(
            run=uuid.uuid4().hex[:12],
            policy=policy,
            wallets=[wallet(i) for i in range(5)],
            trails={a: [] for a in ASSETS},
            pending={},
            last=0,
            shared={},
            closed={},
            alerts={},
        )

        if adaptive:
            for w,name in zip(self.s["wallets"],["Combo trend","Momentum scalp","Reversal scalp","Combo impulse","Volume mission"]):
                w.update(role=name,version="M2.0")

    def step(self, frame):
        s = self.s
        t = frame["ts"]
        events = []
        if t <= s["last"]:
            return []
        s["last"] = t

        def emit(w, act, reason, **x):
            if self.adaptive:
                w["version"]="M2.0"
                if act in ("SELL","SETTLE"):
                    refinement.remember(w,x["position"],x["net"])
            w["last"] = reason
            events.append(
                dict(
                    ts=t,
                    i=w["i"],
                    action=act,
                    reason=reason,
                    mode=mode(w),
                    a=w["asset"],
                    balance=w["available"],
                    reserved=w["reserved"],
                    volume=w["volume"],
                    credit=w["credit"],
                    total=w["pnl"],
                    version="M2.0" if self.adaptive else VERSION,
                )
                | x
            )

        for out in frame["outcomes"]:
            k = out["ticker"]
            if out["at"] > t or out["seen"] > t or out["side"] not in (0, 1):
                continue
            s["closed"][k] = out
            for p in s["pending"].pop(k, []):
                w = s["wallets"][p["i"]]
                hit = int(p["side"] == out["side"])
                for mem in (w["memory"], s["shared"]):
                    r = mem.setdefault(p["key"], [0, 0])
                    r[0] += hit
                    r[1] += 1
                emit(w, "SCORE", "Directional watch only", **p, hit=hit, outcome=out)
        quotes = {
            a: q
            for a, q in frame["quotes"].items()
            if a in ACTIVE
            and q["a"] == a
            and fresh(q, t)
            and q["ticker"] not in s["closed"]
        }
        fs = {a: features(s["trails"][a], q) for a, q in quotes.items()}
        for w in s["wallets"]:
            p = w["position"]
            i = w["i"]
            if p:
                q = quotes.get(p["a"])
                if p["a"]=="COMBO":
                    q=frame.get("comboBooks",{}).get(p["ticker"])
                    if not fresh(q,t):q=None
                d = p["side"]
                k = p["ticker"]
                out = s["closed"].get(k)
                if out:
                    net, bonus = release(w, 100 * int(out["side"] == d), 0)
                    emit(
                        w,
                        "SETTLE",
                        "Official final outcome",
                        position=p,
                        net=net,
                        outcome=out,
                        fee=0,
                    )
                elif q and q["ticker"] == k:
                    offer = estimate(q, d, False)
                    edge = offer[0] - offer[1] - p["cost"] - p["fee"] if offer else None
                    late = q["end"] - t < 180
                    rollback = fs.get(p["a"],{}).get("rollback", [False, False])[d]
                    manual=any(r["i"]==i and r["decision"]==p["decision"] and r["ticker"]==k and r["until"]>=t and offer and offer[0]-offer[1]>=r["floor"] for r in frame.get("cashouts",[]))
                    exit_now = offer and (
                        manual or
                        edge <= -12
                        or rollback
                        or (late and edge <= -5)
                        or (
                            edge >= (3 if "scalp" in p["mode"] else 9)
                            and not 900 <= bid(q, d) <= 990
                        )
                    )
                    if not exit_now:
                        emit(
                            w,
                            "HOLD",
                            "Monitor bid" if offer else "No supported exit",
                            position=p,
                            exitNet=edge,
                        )
                        continue
                    net, bonus = release(w, *offer)
                    emit(
                        w,
                        "SELL",
                        "Manual paper cash out" if manual else "Rollback"
                        if rollback
                        else "Endgame"
                        if late
                        else "Cost-adjusted exit",
                        position=p,
                        net=net,
                        price=offer[0],
                        fee=offer[1],
                        late=late,
                    )
                else:
                    emit(
                        w,
                        "HOLD",
                        "Await official result"
                        if t >= p["end"]
                        else "No fresh matching book",
                        position=p,
                    )
                    continue
                if bonus:
                    emit(w, "CREDIT", "Original stage banked · hypothetical $25 credit")
                w["cool"] = t + 30
                continue
            w["asset"] = ""
            route = mode(w)
            if self.adaptive and i in (0,3) and t>=w["cool"]:
                import combinations
                combinations.update(w,s,frame,quotes,emit)
                continue
            if route == "Stopped" or route.startswith("Combo") or t < w["cool"]:
                emit(
                    w,
                    "SKIP",
                    {
                        "Stopped": "Bankrupt · research only",
                        "Combo recovery": "No verified community combo feed",
                    }.get(route, "Cooldown"),
                )
                continue
            window = int(t // 900)
            if w["window"] != window:
                w.update(window=window, buys=0)
            choices = []
            blocks = {}
            assigned = (
                ACTIVE[(window + i) % len(ACTIVE)] if s["policy"] == "assigned" else None
            )
            for a in ACTIVE:
                if assigned and a != assigned:
                    continue
                if a not in quotes:
                    blocks[a] = "Missing or stale"
                    continue
                c = candidate(w, quotes[a], fs[a], t, s["policy"] != "frozen")
                if isinstance(c, str):
                    blocks[a] = c
                else:
                    if self.adaptive and s["policy"]=="auto":
                        refinement.adjust(w,c,t)
                    choices.append(c)
            if not choices:
                emit(
                    w,
                    "SKIP",
                    next(iter(blocks.values()), "No evidence"),
                    blocked=blocks,
                )
                continue
            pick = max(choices, key=lambda c: c["score"])
            q = quotes[pick["a"]]
            w["asset"] = q["a"]
            d = pick["side"]
            info = dict(
                a=q["a"], side=d, ticker=q["ticker"], key=pick["key"], decision=t
            )
            if w["shadow"] != q["end"]:
                w["shadow"] = q["end"]
                s["pending"].setdefault(q["ticker"], []).append(info | {"i": i})
                emit(w, "WATCH", "First directional study", **info, rank=choices)
            offer = estimate(q, d, True)
            why = None
            if not offer:
                why = "Missing executable size or fee verification"
            elif sum(offer) > min(95, w["available"] // 10):
                why = "10% risk cap"
            elif w["buys"] >= 4:
                why = "Four entries per window"
            emit(
                w,
                "REJECT" if why else "PROPOSE",
                why or "One contract",
                **info,
                rank=choices,
                blocked=blocks,
            )
            if why:
                continue
            charge(w, *offer)
            w["buys"] += 1
            w["position"] = info | dict(
                cost=offer[0], fee=offer[1], end=q["end"], mode=route, qty=1
            )
            emit(
                w,
                "BUY",
                "Ask + stress · modeled only",
                position=w["position"],
                fee=offer[1],
            )
        for a, q in quotes.items():
            s["trails"][a] = [
                r
                for r in s["trails"][a]
                if r["ticker"] == q["ticker"] and t - r["ts"] <= 900
            ] + [q]
        s["closed"] = {k: v for k, v in s["closed"].items() if t - v["seen"] < 3600}
        return events
