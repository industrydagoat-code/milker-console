"""One persistent public Kalshi reader. No account credentials or remote writes."""
import email.utils,http.client,json,time,urllib.parse,urllib.request
HOST="external-api.kalshi.com"

class Public:
    def __init__(self,host=HOST):
        self.host=host
        self.conn=None
    def open(self):
        proxy=urllib.parse.urlsplit(urllib.request.getproxies().get("https",""))
        if proxy.hostname and not urllib.request.proxy_bypass(self.host):
            if proxy.scheme!="http" or proxy.username:
                return None
            conn=http.client.HTTPSConnection(proxy.hostname,proxy.port or 80,timeout=6)
            conn.set_tunnel(self.host,443)
            return conn
        return http.client.HTTPSConnection(self.host,timeout=6)

    def read(self,path,age):
        from market import get
        if self.conn is None:self.conn=self.open()
        if self.conn is None:return get(path,age)
        t=time.time()
        try:
            self.conn.request("GET","/trade-api/v2/"+path,headers={"Cache-Control":"no-cache","Accept":"application/json","User-Agent":"QuantumMilker/1.1"})
            r=self.conn.getresponse()
            body=r.read()
            if r.status!=200:raise ValueError("Kalshi HTTP "+str(r.status))
            now=time.time()
            lag=now-email.utils.parsedate_to_datetime(r.headers["Date"]).timestamp()
            if not -4<=lag<=age:raise ValueError("stale response %.1fs"%lag)
            return json.loads(body),now,round((now-t)*1000),round(lag,3)
        except Exception:
            self.conn.close()
            self.conn=None
            raise

class Latest:
    def __init__(self):
        from market import Feed
        self.source=Feed()
        self.source.fast=Public()
        self.current=(None,"Starting")
        self.switches=0
        self.last_problem=""
        self.last_switch=0
    def alternate(self):
        old=self.source.fast
        if old.conn:old.conn.close()
        self.source.fast=Public("api.elections.kalshi.com" if old.host==HOST else HOST)
        self.switches+=1
        self.last_switch=time.monotonic()
    def loop(self):
        streak=0
        while True:
            start=time.monotonic()
            try:
                try:q=self.source.quote("BTC")
                except (ConnectionError,http.client.RemoteDisconnected,http.client.CannotSendRequest):
                    self.source.fast=Public(self.source.fast.host)
                    q=self.source.quote("BTC")
                self.current=(q,"")
                streak=0
                delay=.65
            except Exception as exc:
                problem=str(exc)[:100]
                self.last_problem=problem
                if (isinstance(exc,(OSError,http.client.HTTPException)) or problem.startswith(("stale response","Kalshi HTTP 5"))) and time.monotonic()-self.last_switch>30:
                    self.alternate()
                previous=self.current[0]
                transient=problem not in ("rollover","thin book","no active market","crossed book") and isinstance(exc,(OSError,http.client.HTTPException))
                if previous and transient and time.time()<previous["end"] and time.time()-previous["ts"]+max(0,previous["lag"])<3:
                    self.current=(previous,"Reconnecting · "+problem)
                else:self.current=(None,problem)
                if problem in ("rollover","thin book","no active market","crossed book"):
                    delay=.8
                else:
                    streak+=1
                    delay=max(5 if '429' in problem else 1,min(30,2**min(5,streak-1)))
                if "404" in problem:self.source.cache.clear()
            time.sleep(max(.15,delay-(time.monotonic()-start)))
    def snapshot(self):
        q,error=self.current
        if not q:raise ValueError(error)
        now=time.time()
        if now>=q["end"] or now-q["ts"]+max(0,q["lag"])>3:raise ValueError("Delayed · waiting for new book")
        return q
