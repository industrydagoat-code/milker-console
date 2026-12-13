"""Shadow comparisons never change M1 paper decisions or wallets.

Each bot tests a proposal derived from the other bots' *earlier* resolved
directions on its own current candidates. One vote per asset, direction,
window and deciding bot, excluding overlapping peer observations.
"""

from paper import NAMES, VERSION


def key(a, d):
    return a + str(d)


def initial():
    return dict(
        proposal="P1 · rerank with prior peer directions",
        version=VERSION,
        waiting=[],
        results=[],
        source={},
        last={},
        counts=[
            dict(
                n=0,
                actual=0,
                peer=0,
                changed=0,
                improved=0,
                harmed=0,
                missed=0,
                eligible=0,
            )
            for _ in NAMES
        ],
    )


def group(s, e):
    d = e["side"]
    a = e["a"]
    i = e["i"]
    return [
        (k, r)
        for k, r in s["source"].get(key(a, d), {}).items()
        if any(j != i for j in r["contributors"])
    ]


def step(lab, x, events):
    t = x["ts"]
    new = []
    for trial in lab["waiting"][:]:
        for o in x["outcomes"]:
            if o["seen"] > t or o["at"] > t:
                continue
            for c in trial["choices"]:
                if c["ticker"] == o["ticker"]:
                    c.update(
                        hit=int(o["side"] == c["side"]), known=t, actualSide=o["side"]
                    )
        if not all("hit" in c for c in trial["choices"]):
            continue
        choices = trial["choices"]
        i = trial["i"]
        counts = lab["counts"][i]
        a, b = [choices[trial[k]]["hit"] for k in ("actual", "peer")]
        trial.update(
            resolved=t,
            missed=bool(not a and any(c["hit"] for c in choices)),
            delta=b - a,
        )
        counts["actual"] += a
        counts["peer"] += b
        counts["n"] += 1
        counts["eligible"] += int(len(choices) > 1)
        counts["changed"] += int(trial["actual"] != trial["peer"])
        counts["improved"] += int(a < b)
        counts["harmed"] += int(a > b)
        counts["missed"] += int(trial["missed"])
        lab["waiting"].remove(trial)
        lab["results"].append(trial)
        new.append(trial)
    # Publish settled choices only after all current choices are captured.
    for e in events:
        if e["action"] != "WATCH":
            continue
        i = e["i"]
        options = []
        for c in e["rank"]:
            q = x["quotes"][c["a"]]
            rows = group(lab, {"a": c["a"], "side": c["side"], "i": i})
            n = len(rows)
            wins = sum(r["hit"] for _, r in rows)
            adjustment = 20 * (wins / n - 0.5) if n >= 10 else 0
            sources = sorted(
                set(j for _, r in rows for j in r["contributors"] if j != i)
            )
            options.append(
                dict(
                    a=c["a"],
                    ticker=q["ticker"],
                    side=c["side"],
                    prior=[wins, n],
                    peers=sources,
                    score=c["score"],
                    test=c["score"] + adjustment,
                )
            )
        actual = next(j for j, c in enumerate(options) if c["a"] == e["a"])
        proposed = max(range(len(options)), key=lambda j: options[j]["test"])
        lab["waiting"].append(
            dict(ts=t, i=i, actual=actual, peer=proposed, choices=options)
        )
    for e in events:
        if e["action"] == "SCORE":
            store = lab["source"].setdefault(key(e["a"], e["side"]), {})
            row = store.setdefault(e["ticker"], dict(hit=e["hit"], contributors=[]))
            row["contributors"].append(e["i"])
            if len(store) > 300:
                store.pop(next(iter(store)))
    lab["results"] = lab["results"][-80:]
    return new


def analyze(frames):
    from paper import Brain

    b = Brain()
    s = initial()
    rows = []
    for x in frames:
        rows.extend(step(s, x, b.step(x)))
    return dict(counts=s["counts"], waiting=s["waiting"], comparisons=rows)
