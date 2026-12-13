import unittest,desk
from paper import Brain,mode
from test_milker import frame,quote
from market import ASSETS
from unittest.mock import patch

def multi(t,b=400):
    return dict(ts=t,quotes={a:quote(t,b,a) for a in ASSETS},outcomes=[],health={})

def ready():
    z=Brain(adaptive=True)
    for t in range(1100,1160,10):z.step(multi(t))
    return z

class Desk(unittest.TestCase):
    def test_separate(self):
        z=ready()
        s=z.s
        alerts=desk.advance(s,frame(1160,460))
        self.assertEqual(alerts[0]["words"],["BTC","BUY","UP"])
        self.assertFalse(any(w["position"] for w in s["wallets"]))
        z.step(frame(1160,460))
        self.assertEqual(desk.advance(s,frame(1170,560))[0]["kind"],"PROFIT")
        z.step(frame(1170,560))
        self.assertEqual(desk.advance(s,frame(1180,400))[0]["kind"],"REVERSAL")
        self.assertIsNone(s["desk"]["BTC"]["position"])
    def test_down_and_expired(self):
        s=ready().s
        self.assertEqual(desk.advance(s,frame(1160,330))[0]["words"],["BTC","BUY","DOWN"])
        self.assertEqual(desk.advance(s,frame(1160,330)|{"ts":1190})[0]["kind"],"WARNING")
        self.assertIsNone(s["desk"]["BTC"]["mark"])
    def test_roles(self):
        z=ready()
        for v in [350,800,1000]:
            for w in z.s["wallets"][:4]:w["available"]=v
            self.assertEqual([mode(w) for w in z.s["wallets"][:4]],["Combo trend","Momentum scalp","Reversal scalp","Combo impulse"])
        z.step(multi(1160,460))
        for i in (0,3):
            w=z.s["wallets"][i]
            self.assertIsNone(w["position"])
            self.assertEqual(len(w["study"]["legs"]),4)
    def test_dedicated(self):
        z=ready()
        f=multi(1160,460)
        book=quote(1160,250,"COMBO")|dict(legs=[[q["ticker"],"yes"] for q in f["quotes"].values()])
        f["comboBooks"]={book["ticker"]:book}
        z.step(f)
        w=z.s["wallets"][0]
        self.assertTrue(w["position"]["legs"])
        self.assertEqual(w["position"]["cost"],27)
        z.step(multi(1170,600))
        self.assertIsNotNone(w["position"])
    def test_manual(self):
        z=ready()
        z.step(multi(1160,460))
        w=z.s["wallets"][1]
        p=w["position"]
        req=dict(i=1,ticker=p["ticker"],decision=p["decision"],until=1180,floor=50)
        z.step(multi(1165,460)|dict(cashouts=[req]))
        self.assertIsNotNone(w["position"])
        ev=z.step(multi(1170,460)|dict(cashouts=[req|dict(floor=43)]))
        self.assertTrue(any(e["reason"]=="Manual paper cash out" for e in ev))
        self.assertIsNone(w["position"])

    def test_cashout_http(self):
        import urllib.request,urllib.error,time,tempfile,json
        from pathlib import Path
        from app import Service,ThreadingHTTPServer,Handler,spawn
        with tempfile.TemporaryDirectory() as tmp:
            service=Service(Path(tmp)/"db",True)
            service.begin()
            now=time.time()
            q=quote(now,end=int(now)+300)
            service.brain.s["wallets"][1].update(position=dict(a="BTC",side=0,ticker=q["ticker"],decision=now-10,cost=41,fee=2,end=q["end"]))
            service.publish(frame(now)|dict(quotes={"BTC":q}))
            with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
                server.service=service
                spawn(server.serve_forever)
                try:
                    url=f"http://127.0.0.1:{server.server_port}/paper-exit"
                    op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                    def send(token):
                        data=json.dumps(dict(i=1,decision=now-10,ticker=q["ticker"],floor=37)).encode()
                        return op.open(urllib.request.Request(url,data=data,headers={"X-Paper":token}))
                    with self.assertRaises(urllib.error.HTTPError):send("bad")
                    with send(service.token) as response:self.assertEqual(response.status,202)
                    self.assertEqual(service.requests.qsize(),1)
                    service.snapshot["frame"]["quotes"]["BTC"]["ts"]-=30
                    with self.assertRaises(urllib.error.HTTPError):send(service.token)
                finally:
                    server.shutdown()
                    service.db.c.close()
