"""Live paper additions. Historical replay remains pinned to M1.0."""
import time
from market import ASSETS,series,get

def remember(w,p,net):
    key=p.get("key")
    if not key:return
    history=w.setdefault("costHistory",{}).setdefault(key,[])
    window=p["end"]
    if history and history[-1][0]==window:history[-1][1]+=net
    else:history.append([window,net])
    del history[:-30]
    if p["mode"].endswith("scalp"):
        w["recoveryNet"]=w.get("recoveryNet",0)+net

def adjust(w,c,t):
    sample=[net for end,net in w.get("costHistory",{}).get(c["key"],[]) if end<=t]
    # Only penalize consistently loss-making comparable windows. Never increase stake.
    penalty=0
    if len(sample)>=10 and sum(n<0 for n in sample)*2>len(sample):
        penalty=min(10,max(0,-sum(sample)/len(sample)))
    c.update(netWindows=len(sample),penalty=penalty,score=c["score"]-penalty)

def scan():
    import urllib.parse
    from market import ts
    out={"at":time.time(),"checked":0,"matches":[],"all":[],"picks":[]}
    cursor=""
    try:
        for _ in range(3):
            path="markets?mve_filter=only&status=open&limit=100"
            if cursor:path+="&cursor="+urllib.parse.quote(cursor,safe="")
            data=get(path,60)[0]
            rows=data.get("markets",[]) or [m for e in data.get("events",[]) for m in e.get("markets",[])]
            for m in rows:
                legs=m.get("mve_selected_legs") or []
                out["checked"]+=1
                if len(legs)<2 or any(not x.get("market_ticker") or x.get("side") not in ("yes","no") for x in legs):continue
                if m.get("status","active")!="active":continue
                item={"ticker":m["ticker"],"legs":[[x["market_ticker"],x["side"]] for x in legs]}
                if all(any(x["market_ticker"].startswith(series(a)+"-") for a in ASSETS) for x in legs):out["matches"].append(item)
                if not m.get("close_time"):continue
                end=ts(m["close_time"])
                if end<=out["at"]:continue
                out["all"].append(item|dict(title=m.get("title") or m["ticker"],end=end,
                    volume=float(m.get("volume_fp") or 0),bid=float(m.get("yes_bid_dollars") or 0),ask=float(m.get("yes_ask_dollars") or 1)))
            cursor=data.get("cursor")
            if not cursor:break
    except Exception as e:out["error"]=type(e).__name__
    if out["all"]:
        out["picks"]=[max(out["all"],key=lambda x:x["volume"]),min(out["all"],key=lambda x:x["end"])]
    return out
