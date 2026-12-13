"""One direction per ticker and call type. No profit or confidence inference."""
def update(s,f,calls):
    state=s.setdefault("directions",{"open":{},"scores":{}})
    waiting=state["open"];scores=state["scores"]
    for o in f["outcomes"]:
        if o["side"] not in (0,1) or max(o["at"],o["seen"])>f["ts"]:continue
        for label,d in waiting.pop(o["ticker"],{}).get("votes",{}).items():
            row=scores.setdefault(label,[0,0])
            row[1]+=1;row[0]+=int(d==o["side"])
    for r in calls:
        if r["a"]!="BTC" or r["kind"] not in ("BUY","SCOUT"):continue
        q=f["quotes"].get("BTC")
        if not q or r["words"][-1] not in ("UP","DOWN"):continue
        label=r["kind"]+" "+r["words"][-1]
        item=waiting.setdefault(q["ticker"],dict(end=q["end"],votes={}))
        item["votes"].setdefault(label,int(r["words"][-1]=="DOWN"))
        r["track"]=summary(scores,label)
        r["remaining"]=max(0,int(q["end"]-f["ts"]))
        r["ask"]=round((q["s"] if r["words"][-1]=="UP" else 1000-q["b"])/10,2)
def summary(scores,label):
    hits,n=scores.get(label,[0,0])
    return (f"{hits/n:.0%} · " if n>=10 else "")+f"{hits}/{n} correct"+(" · collecting" if n<10 else "")
