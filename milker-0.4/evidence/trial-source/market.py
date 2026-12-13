"""Read-only market adapters. Times are UTC Unix seconds, contract prices in mills."""
import concurrent.futures as cf
import json, math, threading, time, urllib.request, urllib.parse, email.utils
from datetime import datetime
from decimal import Decimal

ASSETS = dict(BTC='BRTI', XRP='XRPUSDRTI', ETH='ETHUSDRTI', SOL='SOLUSDRTI')
BASE = 'https://external-api.kalshi.com/trade-api/v2/'
SPOT = 'https://api.exchange.coinbase.com/products/'
def ts(s):
    d=datetime.fromisoformat(s.replace('Z','+00:00'))
    if not d.tzinfo: raise ValueError('timezone missing')
    return d.timestamp()
def mills(v):
    n=Decimal(str(v))*1000
    if not 0<=n<=1000 or n!=int(n): raise ValueError('unsupported precision')
    return int(n)
def number(x):
    x=float(x)
    if not math.isfinite(x) or x<=0: raise ValueError('invalid number')
    return x
def series(a): return 'KX'+a+'15M'
def validate(a,m):
    if not m['ticker'].startswith(series(a)+'-') or ts(m['close_time'])-ts(m['open_time'])!=900:
        raise ValueError('wrong market')
    if ASSETS[a] not in m['rules_primary'] or m['strike_type']!='greater_or_equal':
        raise ValueError('unrecognized settlement terms')
def parsebook(raw):
    out=[]
    for side in ['yes_dollars','no_dollars']:
        levels=sorted([[mills(p),number(q)] for p,q in raw['orderbook_fp'][side]],reverse=True)
        if not levels or not 0<levels[-1][0]<=levels[0][0]<1000: raise ValueError('thin book')
        out.append(levels[:5])
    if sum(x[0][0] for x in out)>=1000: raise ValueError('crossed book')
    return out
def execution(x,ticker):
    if x['ticker']!=ticker or not x['trade_id']: raise ValueError('print identity')
    side=x.get('taker_outcome_side') or x.get('taker_side')
    if side not in ('yes','no'): raise ValueError('unknown exposure')
    p=mills(x[side+'_price_dollars'])
    if not 0<p<1000: raise ValueError('invalid price')
    return dict(id=x['trade_id'],ticker=ticker,ts=ts(x['created_time']),side=int(side=='no'),p=p,q=number(x['count_fp']))
def settled(m,ticker,now):
    if m['ticker']==ticker and m['status']=='finalized' and m['result'] in ('yes','no') and ts(m['close_time'])<=ts(m['settlement_ts'])<=now:
        return dict(ticker=ticker,side=int(m['result']=='no'),at=ts(m['settlement_ts']),seen=now)
def get(path,age=15):
    start=time.time()
    url=path if path.startswith(SPOT) else BASE+path
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'QuantumMilker/0.4 (research terminal)','Accept':'application/json'}),timeout=10) as r:
        data=json.load(r)
        now=time.time()
        lag=now-email.utils.parsedate_to_datetime(r.headers['Date']).timestamp()
        if not -4<=lag<=age: raise ValueError('stale response %.1fs'%lag)
        return data,now,round((now-start)*1000),round(lag,2)
def metadata(a):
    s=get('series/'+series(a),86400)[0]['series']
    return s['ticker']==series(a) and s['fee_type']=='quadratic' and s['fee_multiplier']==1 and s['frequency']=='fifteen_min'
class Feed:
    def __init__(self):
        self.pool=cf.ThreadPoolExecutor(12)
        self.cache={}; self.fees={}; self.health={}; self.pending={}; self.calls=0
        self.lock=threading.Lock()
    def request(self,path,age=15):
        with self.lock: self.calls+=1
        return get(path,age)
    def quote(self,a):
        now=time.time()
        if a not in self.fees or now-self.fees[a][0]>1800:
            try:
                with self.lock:self.calls+=1
                self.fees[a]=(now,metadata(a))
            except Exception:self.fees[a]=(now-1740,False)
        old,m=self.cache.get(a,(0,None))
        if now-old>25 or now>=ts(m['close_time']):
            rows,t,*_=self.request('markets?series_ticker='+series(a)+'&status=open',30)
            m=next((x for x in rows['markets'] if x['status']=='active' and ts(x['open_time'])<=t<ts(x['close_time'])),None)
            if not m: raise ValueError('no active market')
            validate(a,m)
            self.cache[a]=t,m
        ticker=m['ticker']
        b,t,ms,lag=self.request('markets/'+urllib.parse.quote(ticker,safe='')+'/orderbook',10)
        if t>=ts(m['close_time']): raise ValueError('rollover')
        y,n=parsebook(b)
        return dict(a=a,ticker=ticker,end=int(ts(m['close_time'])),ts=t,ms=ms,lag=lag,strike=m.get('floor_strike'),
                    fee=self.fees[a][1],y=y,n=n,b=y[0][0],s=1000-n[0][0])
    def frame(self):
        tasks={a:self.pool.submit(self.quote,a) for a in ASSETS if time.time()>=self.health.get(a,{}).get('retry',0)}
        finals={k:self.pool.submit(self.request,'markets/'+k,60) for k,t in list(self.pending.items())[:8] if t<=time.time()}
        quotes={}; outcomes=[]
        for a,f in tasks.items():
            h=self.health.setdefault(a,dict(errors=0,streak=0))
            try:
                q=quotes[a]=f.result()
                self.pending.setdefault(q['ticker'],q['end']+3)
                h.update(last=q['ts'],ms=q['ms'],lag=q['lag'],error='',streak=0,retry=0)
            except Exception as e:
                h['errors']+=1; h['streak']+=1
                h.update(error=str(e)[:120],retry=time.time()+min(45,2**min(6,h['streak'])))
        for k,f in finals.items():
            self.pending[k]=time.time()+20
            try:
                m,t,*_=f.result()
                v=settled(m['market'],k,t)
                if v:
                    outcomes.append(v);del self.pending[k]
            except Exception: pass
        return dict(ts=time.time(),quotes=quotes,outcomes=outcomes,health=self.health,calls=self.calls)
