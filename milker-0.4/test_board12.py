import unittest,tempfile,json
from unittest.mock import patch
from pathlib import Path
import boards,score
from test_milker import frame
class BoardUpgrade(unittest.TestCase):
 def test_scoring(self):
    f=frame(1200);s={}
    row=dict(a="BTC",kind="BUY",words=["BTC","BUY","UP"])
    score.update(s,f,[row,row])
    x=s["directions"]
    self.assertNotIn("%",row["track"])
    out=dict(ticker=f["quotes"]["BTC"]["ticker"],at=1801,seen=1801,side=0)
    f.update(outcomes=[out],ts=1800)
    score.update(s,f,[])
    self.assertEqual(x["scores"],{})
    f["ts"]=1801
    score.update(s,f,[]);score.update(s,f,[])
    self.assertEqual(x["scores"]["BUY UP"],[1,1])
    self.assertIn("70%",score.summary({"BUY DOWN":[7,10]},"BUY DOWN"))
 def test_enable_preserves_other_channels(self):
    with tempfile.TemporaryDirectory() as tmp,patch.object(boards,'CFG',Path(tmp)/"b.json"),patch("delivery.request",return_value=({"channel_id":"39"},200)),patch("alerts.routes",return_value={"Discord":("test",{},"content")}),patch("builtins.input",return_value="YES"):
        c=dict(tg="592",domain="example.org",routing="calls")
        boards.save(boards.CFG,c)
        boards.scoreboard()
        self.assertEqual(json.loads(boards.CFG.read_text()),c|dict(hook=True))
 def test_board(self):
    q=dict(live=True,end=1800,up=60,down=41,spot=40000,strike=40005,gap=-5,quoteTime=1150,net=0)
    d=dict(now=1150,markets=dict(BTC=q),wallets=[],calls=[dict(a="BTC",kind="BUY",ts=1149,text="paper",words=["BTC","BUY","UP"])],scores={"BUY UP":[9,10]})
    self.assertIn("10:50",boards.board(d))
    self.assertNotIn("UTC",boards.board(d))
    self.assertIn("90% · 9/10",boards.board(d,"Signals"))
    self.assertIn("BUY UP",boards.board(d,"Signals"))
    q["live"]=False
    self.assertIn("Paused",boards.board(d,"Signals"))
 def test_interactive_channel(self):
    import sys
    with tempfile.TemporaryDirectory() as tmp,patch.object(boards,'CFG',Path(tmp)/"b.json"),patch.dict(sys.modules,discord=object()),patch("getpass.getpass",return_value="dummy"),patch("builtins.input",side_effect=["23","34","yes"]):
        boards.save(boards.CFG,dict(hook=True,tg="42",routing="calls"))
        boards.interactive()
        c=json.loads(boards.CFG.read_text())
        self.assertNotIn("hook",c)
        self.assertEqual((c["tg"],c["channel"],c["owner"],c["routing"]),("42","23","34","calls"))
 def test_recover(self):
    import desk,store
    from app import Service
    from paper import Brain
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"paper.sqlite"
        db=store.Store(path).c
        state=Brain(adaptive=True).s
        state["desk"]={"BTC":dict(n=3,wins=1,net=3,last="EXIT",time=0)}
        for a,k,n in [("BTC","EXIT",4),("BTC","SETTLED",-1),("BTC","EXIT",0),("ETH","EXIT",5),("BTC","HOLD",10)]:
            db.execute("insert into alerts values(?,?)",(1,store.pack(dict(a=a,kind=k,evidence=dict(net=n)))))
        db.execute("insert into milker_state values(1,?)",(store.pack(state),))
        db.commit()
        db.close()
        srv=Service(path,True)
        srv.begin()
        self.assertEqual(srv.brain.s["desk"]["BTC"]["losses"],1)
        self.assertEqual(srv.brain.s["run"],state["run"])
        self.assertEqual(srv.db.c.execute("select count(*) from alerts").fetchone()[0],5)
        srv.db.c.close()
 def test_incomplete_history(self):
    import desk,store
    with tempfile.TemporaryDirectory() as tmp:
        db=store.Store(Path(tmp)/"paper.sqlite").c
        s=dict(desk=dict(BTC=dict(n=3,wins=1,net=3)))
        desk.recover_counts(s,db)
        self.assertNotIn("losses",s["desk"]["BTC"])
        db.close()
