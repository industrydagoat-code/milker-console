"""Independent, one-unit paper callouts. Never reads bot actions or balances."""
from paper import features, estimate, fresh, ask
from market import ASSETS, ACTIVE

def advance(state,frame):
    t=frame["ts"]
    signals=state.setdefault("desk",{})
    rows=[]
    outcomes={o["ticker"]:o for o in frame["outcomes"] if o["seen"]<=t and o["at"]<=t}
    for a in ASSETS:
        if a not in ACTIVE and not signals.get(a,{}).get("position"):continue
        z=signals.setdefault(a,dict(last="WAIT",time=0,net=0,n=0,wins=0,losses=0))
        q=frame["quotes"].get(a)
        p=z.get("position")
        z["mark"]=None
        def call(kind,reason,d=None,net=None):
            side="" if d is None else ("DOWN" if d else "UP")
            words=[a,kind]+([side] if side else [])
            if kind=="EXIT" and net is not None and net>0:words=[a,"TAKE",side]
            if net is not None and kind in ("EXIT","SETTLED") and net and "TAKE" not in words:words.append("PROFIT" if net>0 else "LOSS")
            z.update(last=kind,time=t,reason=reason,side=side)
            rows.append(dict(a=a,ts=t,kind=kind,words=words,priority=2 if kind in ("SCOUT","HOLD") else 3,
                text=("Paper "+side+" · "+reason+("" if net is None else f" · {net:+d}¢ net")),
                evidence=dict(position=p,net=net,quote=q,features=z.get("features"),result=outcomes.get((p or {}).get("ticker")))))
        def close(kind,reason,net):
            if "losses" in z:z["losses"]+=int(net<0)
            call(kind,reason,p["side"],net)
            z.update(position=None,mark=None,n=z["n"]+1,net=z["net"]+net,wins=z["wins"]+int(net>0))
        if p and p["ticker"] in outcomes:
            close("SETTLED","Official result",100*int(outcomes[p["ticker"]]["side"]==p["side"])-p["paid"])
            continue
        if not fresh(q,t) or (p and q["ticker"]!=p["ticker"]):
            if z["last"] not in ("WAIT","WARNING","SETTLED","EXIT"):
                call("WARNING","Awaiting settlement" if p and t>=p["end"] else "Price feed unavailable")
            continue
        f=features(state["trails"][a],q)
        z["features"]=f
        if p:
            d=p["side"]
            offer=estimate(q,d,False)
            if not offer:
                if z["last"]!="WARNING":call("WARNING","No supported exit",d)
                continue
            net=offer[0]-offer[1]-p["paid"]
            z["mark"]=net
            if f and (f["rollback"][d] or f["short"]*(1-2*d)<=-30):
                call("REVERSAL","Adverse move",d,net)
                close("EXIT","Reversal exit",net)
            elif net>=9 or net<=-12 or q["end"]-t<=20:
                if net<0:call("CAUTION","Loss or expiry risk",d,net)
                close("EXIT","Target, downside limit or expiry",net)
            elif net>0 and not p.get("green"):
                p["green"]=True
                call("PROFIT","Positive modeled exit after costs",d,net)
            elif net<=-8 and not p.get("risk"):
                p["risk"]=True
                call("CAUTION","Downside pressure",d,net)
            elif t-z["time"]>=45:call("HOLD","Tracking open paper unit",d,net)
            continue
        if z.get("traded")==q["ticker"]:continue
        if not f or q["end"]-t<30:continue
        move=f["move"]
        d=int(move<0)
        if abs(move)<20:continue
        if f["spread"]>30 or f["rollback"][d]:
            if t-z["time"]>45:call("CAUTION","Spread or rollback guard")
            continue
        offer=estimate(q,d,True)
        if not offer or not 30<=ask(q,d)<=890:continue
        if abs(move)>=30 and f["short"]*move>0 and abs(f["short"])>=10:
            p=dict(ticker=q["ticker"],end=q["end"],side=d,paid=sum(offer),entry=t)
            z.update(position=p,traded=q["ticker"])
            call("BUY",f"One modeled unit · {sum(offer)}¢ including fee",d)
        elif z.get("scout")!=q["ticker"]:
            z["scout"]=q["ticker"]
            call("SCOUT","Watching movement, no fill",d)
    return rows

def recover_counts(state, db):
    """Older releases stored the market and event kind inside compressed payloads."""
    from store import unpack
    import zlib
    pending = {}
    for a, z in state.get("desk", {}).items():
        if "losses" in z:
            continue
        if not z.get("n"):
            z["losses"] = 0
        else:
            pending[a] = []
    if not pending:
        return
    # Only publish verified counts. An incomplete history leaves losses unknown.
    for (blob,) in db.execute("SELECT payload FROM alerts ORDER BY rowid DESC"):
        try:
            row = unpack(blob)
        except (ValueError, TypeError, OSError, EOFError, zlib.error):
            break
        if not isinstance(row, dict) or row.get("kind") not in ("EXIT", "SETTLED"):
            continue
        a = row.get("a")
        if not isinstance(a, str) or a not in pending:
            continue
        evidence = row.get("evidence")
        net = evidence.get("net") if isinstance(evidence, dict) else None
        values = pending[a]
        z = state["desk"][a]
        if type(net) is not int:
            del pending[a]
        else:
            values.append(net)
            if len(values) == z["n"]:
                if sum(values) == z.get("net") and sum(x > 0 for x in values) == z.get("wins"):
                    z["losses"] = sum(x < 0 for x in values)
                del pending[a]
        if not pending:
            break
