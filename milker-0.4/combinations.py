"""Watch real legs separately from any standalone priced combo."""
import time,urllib.parse
from market import ACTIVE,get,parsebook,ts
from paper import fresh,estimate,charge,features

def fetch(listing):
    k=listing["ticker"]
    path="markets/"+urllib.parse.quote(k,safe="")
    m=get(path,10)[0]["market"]
    if m["ticker"]!=k or m["status"]!="active":return
    legs=[[x["market_ticker"],x["side"]] for x in m["mve_selected_legs"]]
    if sorted(legs)!=sorted(listing["legs"]):return
    series=m["event_ticker"].split("-")[0]
    meta=get("series/"+urllib.parse.quote(series,safe=""),86400)[0]["series"]
    if meta["ticker"]!=series or meta["fee_type"]!="quadratic" or meta["fee_multiplier"]!=1:return
    raw,t,_,lag=get(path+"/orderbook",10)
    y,n=parsebook(raw)
    return dict(ticker=k,ts=t,lag=lag,end=ts(m["close_time"]),b=y[0][0],s=1000-n[0][0],y=y,n=n,legs=legs,fee=True)

def update(w,s,frame,quotes,emit):
    t=frame["ts"]
    watch=w.get("study")
    if watch and not watch.get("done"):
        for leg in watch["legs"]:
            result=s["closed"].get(leg["ticker"])
            if result:leg["hit"]=result["side"]==leg["side"]
        if all("hit" in l for l in watch["legs"]):
            watch["done"]=True
            hit=all(l["hit"] for l in watch["legs"])
            tally=w.setdefault("studyScore",[0,0])
            tally[0]+=int(hit)
            tally[1]+=1
            emit(w,"LEGS","All legs correct" if hit else "At least one missed",study=watch.copy())
        elif t>=watch["end"]:
            emit(w,"SKIP","Waiting for official leg results")
            return
    if len(ACTIVE)==1:
        emit(w,"SKIP","Bitcoin only · no new multi-asset legs")
        return
    if not watch or watch.get("done"):
        if watch and watch["end"]>t:return
        options=[]
        for a,q in quotes.items():
            f=features(s["trails"][a],q)
            if not f or q["end"]-t<45 or f["spread"]>30:continue
            move=f["move"] if w["i"]==0 else f["short"]
            if abs(move)<(20 if w["i"]==0 else 10):continue
            d=int(move<0)
            if f["rollback"][d]:continue
            options.append(dict(a=a,ticker=q["ticker"],side=d,end=q["end"],strength=abs(move)))
        options.sort(key=lambda x:-x["strength"])
        if len(options)<2 or len({o["end"] for o in options})!=1:
            emit(w,"SKIP","Need two aligned legs with fresh movement")
            return
        watch=w["study"]=dict(legs=options,end=options[0]["end"],start=t)
        emit(w,"LEGS","Unpriced multi-leg study",study=watch.copy())
    w["asset"]=""
    legs=sorted([[o["ticker"],"no" if o["side"] else "yes"] for o in watch["legs"]])
    if watch.get("entered") or t>=watch["end"]-30:
        emit(w,"SKIP","Tracking legs to resolution")
        return
    for q in frame.get("comboBooks",{}).values():
        if sorted(q["legs"])!=legs or not fresh(q,t) or q["end"]!=watch["end"] or q["s"]-q["b"]>30:continue
        offer=estimate(q,0,True)
        if not offer or sum(offer)>min(95,w["available"]//10):continue
        charge(w,*offer)
        watch["entered"]=True
        w["position"]=dict(a="COMBO",ticker=q["ticker"],side=0,decision=t,end=q["end"],mode=w["role"],cost=offer[0],fee=offer[1],qty=1,legs=legs,key=w["role"])
        w["asset"]="COMBO"
        emit(w,"BUY","Dedicated combo quote · paper",position=w["position"],fee=offer[1])
        return
    emit(w,"SKIP","Study only · no matching supported combo quote")
