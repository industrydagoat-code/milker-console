"""Reproducible chronological evaluation. No assumed liquidity on candles."""

import collections, time, json, gzip
from pathlib import Path
from market import ASSETS, validate, ts, settled, mills
from paper import Brain

ROOT = Path(__file__).resolve().parent


def historical():
    frames = {}
    windows = {}
    errors = []

    def frame(t):
        return frames.setdefault(t, dict(ts=t, quotes={}, outcomes=[]))

    for a in ASSETS:
        ms = json.loads((ROOT / "history" / (a + "markets")).read_text())["markets"][
            :100
        ]
        idx = {m["ticker"]: m for m in ms}
        for path in sorted((ROOT / "history").glob(a + "[0-9]*")):
            for z in json.loads(path.read_text())["markets"]:
                k = z["market_ticker"]
                m = idx[k]
                validate(
                    a,
                    m
                    | {
                        "rules_primary": m["rules_primary"].replace(
                            "SOLUSD_RTI", "SOLUSDRTI"
                        )
                    },
                )
                end = int(ts(m["close_time"]))
                at = ts(m["settlement_ts"])
                out = settled(m, k, at)
                if not out:
                    raise ValueError(k)
                frame(at)["outcomes"].append(out)
                counts = windows.setdefault(end, {})
                counts[a] = 0
                for bar in z["candlesticks"]:
                    t = bar["end_period_ts"]
                    if not end - 900 < t < end:
                        continue
                    try:
                        b, h = [
                            mills(bar[x]["close_dollars"])
                            for x in ("yes_bid", "yes_ask")
                        ]
                    except Exception:
                        errors.append([k, t, "missing"])
                        continue
                    if not 0 < b < h < 1000:
                        errors.append([k, t, "invalid book"])
                        continue
                    q = dict(a=a, ticker=k, ts=t, end=end, b=b, s=h, historical=True)
                    assert a not in frame(t)["quotes"]
                    frame(t)["quotes"][a] = q
                    counts[a] += 1
    return [frames[t] for t in sorted(frames)], windows, errors


def report(brain, events):
    rows = []
    for w in brain.s["wallets"]:
        ev = [e for e in events if e["i"] == w["i"]]
        scores = [e for e in ev if e["action"] == "SCORE"]
        rows.append(
            dict(
                bot=w["name"],
                actions=dict(collections.Counter(e["action"] for e in ev)),
                choices=dict(
                    collections.Counter(e["a"] for e in ev if e["action"] == "WATCH")
                ),
                UP=[
                    sum(e["hit"] for e in scores if not e["side"]),
                    sum(1 for e in scores if not e["side"]),
                ],
                DOWN=[
                    sum(e["hit"] for e in scores if e["side"]),
                    sum(1 for e in scores if e["side"]),
                ],
                hits=sum(e["hit"] for e in scores),
                n=len(scores),
                net=w["pnl"],
                fees=w["fees"],
                available=w["available"],
                banked=w["reserved"],
                volume=w["volume"],
                credit=w["credit"],
                open=w["position"],
                drawdown=w["drawdown"],
                recovery_actions=sum(
                    "scalp" in e["mode"] or "Combo" in e["mode"] for e in ev
                ),
            )
        )
    return rows


def save(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1))


def run(frames, name):
    results = {}
    for policy in ["auto", "assigned", "frozen"]:
        brain = Brain(policy)
        events = []
        with gzip.open(
            ROOT / "evidence" / (name + "-" + policy + ".jsonl.gz"), "wt"
        ) as f:
            for x in frames:
                ev = brain.step(x)
                if ev:
                    f.write(json.dumps(ev, separators=(",", ":")) + "\n")
                events.extend(ev)
        results[policy] = report(brain, events)
    return results


if __name__ == "__main__":
    start = time.monotonic()
    frames, windows, errors = historical()
    r = run(frames, "historical")
    print(
        len(windows),
        sum(min(v.values()) > 0 and len(v) == 4 for v in windows.values()),
        len(errors),
        len(frames),
    )
    for k, v in r.items():
        print(k, [(x["hits"], x["n"]) for x in v])
    save(
        ROOT / "evidence/historical.json",
        dict(
            results=r,
            windows=windows,
            excluded=errors,
            seconds=time.monotonic() - start,
        ),
    )
