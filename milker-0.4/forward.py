"""Concurrent forward evaluation of independently funded experiments."""

from benchmark import ROOT, report, save
from market import ASSETS
from paper import Brain
import sys,json,gzip,time


def follow(path, begin, end):
    if end <= begin or begin % 900 or end % 900:
        raise ValueError("use increasing UTC quarter-hour boundaries")
    if any((ROOT / "evidence").glob("forward*")):
        raise FileExistsError("preserve original evidence; use a fresh run directory")
    brains = {k: Brain(k) for k in ["auto", "assigned", "frozen"]}
    events = {k: [] for k in brains}
    stats = {}
    seen = set()
    pending = set()
    with (
        open(path) as src,
        gzip.open(ROOT / "evidence/forward-frames.jsonl.gz", "wt") as trace,
        open(ROOT / "evidence/decision-timing.jsonl", "x") as dst,
    ):
        while True:
            line = src.readline()
            if not line:
                if time.time() > end + 115:
                    break
                time.sleep(0.2)
                continue
            x = json.loads(line)
            t = x["ts"]
            if t < begin:
                continue
            if t >= end:
                x["quotes"] = {}
            x["outcomes"] = [o for o in x["outcomes"] if o["ticker"] in pending]
            if t < end:
                window = stats.setdefault(int(t // 900) * 900, {a: [] for a in ASSETS})
                for a, q in x["quotes"].items():
                    if t < q["end"] <= end:
                        pending.add(q["ticker"])
                        window[a].append(round(t, 3))
            for o in x["outcomes"]:
                seen.add(o["ticker"])
            trace.write(json.dumps(x) + "\n")
            trace.flush()
            for k, b in brains.items():
                e = b.step(x)
                events[k].extend(e)
                dst.write(json.dumps([k, e, time.time()]) + "\n")
            dst.flush()
            r = {k: report(b, events[k]) for k, b in brains.items()}
            save(
                ROOT / "evidence/forward.json",
                dict(
                    begin=begin,
                    end=end,
                    last=t,
                    results=r,
                    pending=sorted(pending - seen),
                    samples=stats,
                ),
            )
            if t >= end and seen == pending:
                break
    for k in brains:
        with gzip.open(ROOT / "evidence" / ("forward-" + k + ".jsonl.gz"), "wt") as f:
            for e in events[k]:
                f.write(json.dumps(e) + "\n")


if __name__ == "__main__":
    follow(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
