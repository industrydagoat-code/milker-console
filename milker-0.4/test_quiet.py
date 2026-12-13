import unittest,os,tempfile,json
from unittest.mock import patch,Mock
import alerts,delivery,boards,refinement
from pathlib import Path
from urllib.error import HTTPError

class Quiet(unittest.TestCase):
    def test_spam(self):
        with patch.dict(os.environ,dict(MILKER_DISCORD="https://discord.com/api/webhooks/123/unit",MILKER_PRIORITY="1"),clear=True),patch("alerts.threading.Thread"):
            msg=dict(a="BTC",kind="BUY",priority=3,words=["BTC","BUY","UP"],text="Paper UP")
            p=alerts.Push()
            p.submit(msg)
            self.assertTrue(p.queues["Discord"].empty())
            os.environ["MILKER_ROUTING"]="calls"
            p=alerts.Push()
            for i in range(100):p.submit(dict(a="ETH",kind="Spike",priority=3,text="ignored"))
            self.assertTrue(p.queues["Discord"].empty())
            p.batch([msg,msg|dict(a="SOL")])
            for i in range(100):p.submit(msg)
            self.assertEqual(p.queues["Discord"].qsize(),1)
            self.assertIn("SOL",p.queues["Discord"].get()[1])
    def test_hook(self):
        with patch("delivery.request",return_value=({"id":"34","channel_id":"56"},200)) as req:
            s=delivery.send("Discord",("https://discord.com/api/webhooks/123/fake",{},"content"),"sample")
            self.assertIn("channel 56",s)
            self.assertIn("wait=true",req.call_args.args[0])
        self.assertNotIn("secret",delivery.error(HTTPError("secret",404,"secret",{},None)))
    def test_hook_edits(self):
        with tempfile.TemporaryDirectory() as d,patch.object(boards,"HOME",Path(d)),patch("boards.public",return_value=dict(now=10,markets={},calls=[],wallets=[])),patch("alerts.routes",return_value={"Discord":("mock",{},"content")}),patch("delivery.request",return_value=({"id":"55","channel_id":"33"},200)) as req,patch("boards.time.sleep",side_effect=KeyboardInterrupt):
            s=Mock(board_status={})
            for _ in range(2):
                with self.assertRaises(KeyboardInterrupt):boards.webhook(s)
            self.assertEqual(req.call_count,4)
            self.assertEqual(req.call_args.args[2],"PATCH")
    def test_noncrypto(self):
        x=dict(status="active",close_time="2099-01-01T00:00:00Z",ticker="ABC",mve_selected_legs=[dict(market_ticker=k,side="yes") for k in ["sport","other"]])
        with patch("refinement.get",return_value=({"markets":[x,x|dict(status="finalized")]},)):
            d=refinement.scan()
            self.assertEqual(len(d["all"]),1)
            self.assertFalse(d["matches"])
