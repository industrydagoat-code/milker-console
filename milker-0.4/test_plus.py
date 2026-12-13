import unittest,tempfile,os
from pathlib import Path
from unittest.mock import patch
import refinement as ref,channels
class Changes(unittest.TestCase):
    def test_window(self):
        w={}
        for end in range(1,11):
            for net in [-14,8]:
                ref.remember(w,dict(key="X",mode="Momentum scalp",end=end),net)
        self.assertEqual(w["recoveryNet"],-60)
        c=dict(key="X",score=90)
        ref.adjust(w,c,9)
        self.assertEqual(c["score"],90)
        ref.adjust(w,c,10)
        self.assertEqual(c["score"],84)
        c=dict(key="Y",score=90)
        ref.adjust(w,c,20)
        self.assertEqual(c["score"],90)
    def test_combo(self):
        legs=[dict(market_ticker="KX"+a+"15M-TEST",side="yes") for a in ("BTC","SOL")]
        data=dict(events=[dict(markets=[dict(ticker="A",mve_selected_legs=legs),dict(ticker="B",mve_selected_legs=legs+[dict(market_ticker="OTHER")])])])
        with patch("refinement.get",return_value=[data]):
            self.assertEqual([m["ticker"] for m in ref.scan()["matches"]],["A"])
    def test_private_setup(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{},clear=True),patch.object(channels,"CONFIG",Path(d)/"alerts.json"),patch("getpass.getpass",side_effect=["https://discord.com/api/webhooks/123/test","123:test","42"]),patch("builtins.input",side_effect=["2","NO"]),patch("urllib.request.urlopen") as send:
            channels.setup()
            self.assertFalse(send.called)
            self.assertEqual(channels.CONFIG.stat().st_mode & 0o777,0o600)
            os.environ.clear()
            channels.load()
            self.assertEqual(set(channels.routes()),{"Telegram","Discord"})
