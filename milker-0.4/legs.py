"""Public reads only. Each selected side is priced on its own market."""
import time,urllib.parse,threading
from concurrent.futures import ThreadPoolExecutor
from market import get,ts,number

def inspect(m,ticker,when,lag):
    if m["ticker"]!=ticker:raise ValueError("wrong leg")
    base=dict(title=m.get("title") or ticker,at=when-max(0,lag),end=ts(m["close_time"]))
    if m.get("status")=="finalized" and m.get("result") in ("yes","no") and base["end"]<=when:
        return dict(base,result=m["result"])
    if m.get("status")!="active" or when>=base["end"]:return base
    for d in ("yes","no"):
        try:
            v=number(m[d+"_bid_dollars"])
            if 0<v<1:base[d]=round(v*100,3)
        except (ValueError,KeyError,TypeError):pass
    return base

def fetch(k):
    data,t,_,lag=get("markets/"+urllib.parse.quote(k,safe=""),10)
    return inspect(data["market"],k,t,lag)

class Tracker:
    def __init__(self):
        self.values={}
        self.watch={}
        self.lock=threading.Lock()
    def select(self,items):
        with self.lock:self.watch={k:time.time()+35 for k,d in items}
    def loop(self,service):
        pool=ThreadPoolExecutor(4)
        while True:
            now=time.time()
            keys=set()
            for w in service.snapshot.get("wallets",[]):
                p=w.get("position") or {}
                keys.update(k for k,d in p.get("legs",[]))
                study=w.get("study") or {}
                if not study.get("done"):keys.update(l["ticker"] for l in study.get("legs",[]))
            with self.lock:keys.update(k for k,t in self.watch.items() if t>now)
            vals={k:v for k,v in self.values.items() if k in keys}
            jobs={k:pool.submit(fetch,k) for k in keys if not vals.get(k,{}).get("result")}
            for k,f in jobs.items():
                try:vals[k]=f.result()
                except Exception:pass
            self.values=vals
            time.sleep(5 if keys else 1)
