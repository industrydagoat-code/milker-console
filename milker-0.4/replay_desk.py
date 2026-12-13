"""Retrospective replay. No new forward evidence or network requests."""
import json
from collections import Counter
from audit import lines
from paper import Brain
import desk
def run():
    z=Brain(adaptive=True)
    frames=lines("forward-frames.jsonl.gz")
    calls=Counter()
    for x in frames:
        rows=desk.advance(z.s,x)
        calls.update(r["kind"] for r in rows)
        for e in z.step(x):
            if e["action"]=="BUY":
                assert e["i"] not in (0,3)
                assert e["i"]==4 or "scalp" in e["position"]["mode"]
    return dict(frames=len(frames),calls=dict(calls),desk={a:{k:d.get(k) for k in ["n","wins","net","position"]} for a,d in z.s["desk"].items()},wallets=[{k:w.get(k) for k in ["name","role","pnl","trades","studyScore","position","volume"]} for w in z.s["wallets"]])
if __name__=="__main__":print(json.dumps(run(),indent=2))
