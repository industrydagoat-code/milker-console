"""Independent replay and integer reconciliation of the archived trials."""

from collections import Counter
import json, gzip
from benchmark import ROOT, report, historical, save
from paper import Brain, estimate, ask, bid, fresh
from market import ASSETS
from lab import analyze

E = ROOT / "evidence"


def read(name):
    return json.loads((E / name).read_text())


def lines(name):
    with gzip.open(E / name, "rt") as f:
        return [json.loads(s) for s in f]


def reconciliation(events, frames, bot):
    cash = 1000
    position = None
    net = 0
    buys = 0
    savings = 0
    credit = 0
    volume = 0
    trades = []
    declines = Counter()
    used = set()
    fees = 0
    for e in events:
        if e["i"] != bot:
            continue
        act = e["action"]
        t = e["ts"]
        x = frames[t]
        if act in ("REJECT", "SKIP"):
            declines[e["reason"]] += 1
        if act == "BUY":
            p = e["position"]
            q = x["quotes"][p["a"]]
            assert (
                not position
                and p["decision"] == t
                and p["ticker"] == q["ticker"]
                and fresh(q, t)
            )
            assert (p["cost"], p["fee"]) == estimate(q, p["side"], True)
            assert p["cost"] + p["fee"] <= min(cash // 10, 95)
            assert (bot, t) not in used
            used.add((bot, t))
            position = p
            buys += 1
            cash -= p["cost"] + p["fee"]
            fees += p["fee"]
            if bot == 4 and not credit:
                volume += p["cost"]
        if act in ("SELL", "SETTLE"):
            p = e["position"]
            assert p == position
            if act == "SETTLE":
                out = e["outcome"]
                assert out["ticker"] == p["ticker"] and out["at"] <= out["seen"] <= t
                value = int(out["side"] == p["side"]) * 100
                rawExit = value * 10
            else:
                q = x["quotes"][p["a"]]
                assert q["ticker"] == p["ticker"] and fresh(q, t)
                assert (e["price"], e["fee"]) == estimate(q, p["side"], False)
                rawExit = bid(q, p["side"])
                value = e["price"]
            actual = value - e["fee"] - p["cost"] - p["fee"]
            assert actual == e["net"]
            cash += value - e["fee"]
            fees += e["fee"]
            net += actual
            position = None
            if bot == 4 and volume >= 2500 and not credit:
                credit = 2500
                savings += cash
                cash = credit
            elif bot == 4 and credit and actual > 0:
                cash -= actual
                savings += actual
            rawEntry = ask(frames[p["decision"]]["quotes"][p["a"]], p["side"])
            cost = p["fee"] + e["fee"]
            trades.append(
                dict(
                    bot=bot,
                    asset=p["a"],
                    ts=p["decision"],
                    ticker=p["ticker"],
                    side=p["side"],
                    mode=p["mode"],
                    end=t,
                    exit=act,
                    why=e["reason"],
                    net=actual,
                    fees=cost,
                    rawAskMills=rawEntry,
                    rawExitMills=rawExit,
                    stressAndRoundingMills=rawExit - rawEntry - 10 * (actual + cost),
                )
            )
        assert (cash, savings, net, credit, volume) == (
            e["balance"],
            e["reserved"],
            e["total"],
            e["credit"],
            e["volume"],
        )
    assert (
        cash + savings + (position["cost"] + position["fee"] if position else 0)
        == 1000 + net + credit
    )
    return dict(
        cash=cash,
        banked=savings,
        net=net,
        credit=credit,
        fees=fees,
        position=position,
        volume=volume,
        buys=buys,
        wins=sum(r["net"] > 0 for r in trades),
        losses=sum(r["net"] < 0 for r in trades),
        closed=len(trades),
        stressMills=sum(r["stressAndRoundingMills"] for r in trades),
        rejections=declines,
        trades=trades,
    )


def compare(f, policy, kind):
    z = Brain(policy)
    events = []
    for x in f:
        events.extend(z.step(x))
    original = lines(kind + "-" + policy + ".jsonl.gz")
    if kind == "historical":
        original = [x for v in original for x in v]
    assert events == original
    assert report(z, events) == read(kind + ".json")["results"][policy]
    idx = {x["ts"]: x for x in f}
    return [reconciliation(events, idx, i) for i in range(5)]


def audit():
    s = read("forward.json")
    f = lines("forward-frames.jsonl.gz")
    assert all(x["ts"] < y["ts"] for x, y in zip(f, f[1:]))
    stats = []
    for start in range(s["begin"], min(s["end"],int(s["last"])+1), 900):
        frames = [x for x in f if start <= x["ts"] < start + 900]
        counts = {}
        for a in ASSETS:
            times = (
                [start]
                + [x["ts"] for x in frames if fresh(x["quotes"].get(a), x["ts"])]
                + [start + 900]
            )
            counts[a] = dict(
                samples=len(times) - 2,
                longestGap=round(max(v - u for u, v in zip(times, times[1:])), 1),
            )
        stats.append(
            dict(
                start=start,
                cycles=len(frames),
                synchronized=sum(
                    all(fresh(x["quotes"].get(a), x["ts"]) for a in ASSETS)
                    for x in frames
                ),
                markets=counts,
            )
        )
    data = dict(
        coverage=stats, official=[o for x in f for o in x["outcomes"]], policies={}
    )
    for k in ["auto", "assigned", "frozen"]:
        data["policies"][k] = compare(f, k, "forward")
        print(k, [(x["closed"], x["net"], x["fees"]) for x in data["policies"][k]])
    for k in ["auto", "assigned", "frozen"]:
        compare(historical()[0], k, "historical")
    data["shadow"] = analyze(f)
    save(E / "reconciliation.json", data)
    return data


if __name__ == "__main__":
    audit()
