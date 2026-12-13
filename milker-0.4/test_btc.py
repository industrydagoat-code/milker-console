import unittest,legs,personal
from unittest.mock import patch
class Review(unittest.TestCase):
 def test_99_is_not_settled(self):
    m=dict(close_time="2026-01-01T00:00:00Z",status="active",ticker="K",yes_bid_dollars="0.99",no_bid_dollars="0.00",result="yes")
    info=legs.inspect(m,"K",1500000000,1)
    self.assertEqual(info['yes'],99)
    self.assertNotIn("no",info)
    self.assertNotIn("result",info)
    m["status"]="finalized"
    final=legs.inspect(m,"K",1800000000,1)
    self.assertEqual(final['result'],"yes")
    self.assertNotIn('yes',final)
 def test_votes(self):
    k="KXBTC15M-A";f=dict(ticker=k,action="buy",side="yes",fee_cost="0.001")
    r=personal.summarize([f,f,f|dict(action="sell"),f|dict(ticker="KXETH15M-B")],{k:"yes"})
    self.assertIn("0.003",r[0]);self.assertIn("1 correct of 1",r[1])
    self.assertIn("0 correct of 0",personal.summarize([f,f|dict(side="no")],{k:"yes"})[1])
 def test_get_only(self):
    with patch("personal.http.client.HTTPSConnection") as c,patch("personal.sign",return_value="test"):
        r=c.return_value.getresponse.return_value;r.status=200;r.read.return_value=b'{"fills":[]}'
        list(personal.fills("test",None))
        method,path=c.return_value.request.call_args.args
        self.assertEqual(method,"GET")
        self.assertEqual(path.split("?")[0],personal.PATH)
 def test_movement_call(self):
    import alerts
    from test_milker import frame
    f=frame(1120,500)
    r={"a":"BTC","kind":"Velocity","priority":2,"ts":1120,"evidence":[frame(1116,440)["quotes"]["BTC"],f["quotes"]["BTC"]]}
    self.assertEqual(alerts.important({},f,[r])[0]["words"],["BTC","MOVE","UP"])
    r["evidence"][0]["ts"]=1010
    self.assertFalse(alerts.important({},f,[r]))
class Freshness(unittest.TestCase):
 def test_stale_and_expired(self):
    import fast
    reader=fast.Latest()
    with patch("fast.time.time",return_value=100):
        reader.current=(dict(ts=98,end=180,lag=.2),"")
        self.assertTrue(reader.snapshot())
        reader.current=(dict(ts=98,end=180,lag=1.1),"")
        self.assertRaises(ValueError,reader.snapshot)
        reader.current=(dict(ts=99,end=100,lag=0),"")
        self.assertRaises(ValueError,reader.snapshot)
 def test_reuse(self):
    import fast
    from email.utils import formatdate
    with patch.object(fast.Public,"open") as conn:
        r=conn.return_value.getresponse.return_value
        r.status=200;r.read.return_value=b'{}';r.headers={"Date":formatdate(usegmt=True)}
        p=fast.Public()
        for _ in range(2):p.read("markets/test",3)
        self.assertEqual(conn.call_count,1)
        self.assertEqual(conn.return_value.request.call_count,2)
