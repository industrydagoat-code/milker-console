import asyncio,hmac,json,os,tempfile,time,threading,unittest,urllib.request,urllib.error
from pathlib import Path
from unittest.mock import patch,Mock
from app import Service
from boards import Telegram,board,public,VIEWS,discord_panel
import boards,mobile
from test_milker import frame

def signed(token,owner,t):
    from urllib.parse import urlencode
    d=dict(auth_date=str(t),user=json.dumps({"id":owner}),query_id="abc")
    key=hmac.digest(b"WebAppData",token.encode(),"sha256")
    d["hash"]=hmac.digest(key,"\n".join(k+"="+d[k] for k in sorted(d)).encode(),"sha256").hex()
    return urlencode(d)

class Boards(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.s=Service(self.root/"a.db",True);self.s.begin();self.addCleanup(self.s.db.c.close)
        self.s.publish(frame(1100));self.state=self.s.state();self.state["now"]=1100
    def test_views(self):
        d=public(self.state)
        self.assertTrue(d["markets"]["BTC"]["live"])
        self.assertIn("41¢",board(d,"Market"))
        self.assertNotIn(self.s.token,json.dumps(d))
        for v in VIEWS:self.assertIn("PAPER ONLY",board(d,v))
        self.state["now"]+=20
        self.assertIsNone(public(self.state)["markets"]["BTC"]["up"])
    def test_pair(self):
        with patch.object(boards,"HOME",self.root),patch.dict(os.environ,MILKER_CHAT="41",MILKER_TELEGRAM_TOKEN="42:test"):
            tg=Telegram(self.s,dict(tg="41"))
            tg.api=Mock(return_value={"message_id":55})
            tg.update("market");tg.update("market")
            self.assertEqual([c.args[0] for c in tg.api.call_args_list],["sendMessage","editMessageText"])
            tg.api.reset_mock()
            msg={"message":{"chat":{"id":41,"type":"private"},"from":{"id":42},"text":"SOL"}}
            tg.handle(msg);tg.api.assert_not_called()
            msg["message"]["from"]["id"]=41
            tg.handle(msg);self.assertEqual(tg.a,"SOL")
            self.assertTrue(tg.keyboard()["is_persistent"])
    def test_signature(self):
        raw=signed("abc",123,2000)
        self.assertTrue(mobile.valid(raw,"abc",123,2000))
        for v in [(raw,"def",123,2000),(raw,"abc",234,2000),(raw,"abc",123,6001),(raw+"&user=evil","abc",123,2000),(raw.replace("abc","xyz"),"abc",123,2000)]:
            self.assertFalse(mobile.valid(*v))
    def test_mobile(self):
        with mobile.ThreadingHTTPServer(("127.0.0.1",0),mobile.Mobile) as srv:
            srv.domain="test.invalid";srv.owner=41;srv.token="mock";srv.service=self.s
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            try:
                op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                def send(uid,path="/snapshot",origin="https://test.invalid"):
                    req=urllib.request.Request(f"http://127.0.0.1:{srv.server_port}"+path,data=signed("mock",uid,int(time.time())).encode(),headers={"Origin":origin})
                    return op.open(req)
                with send(41) as r:self.assertNotIn("token",json.load(r))
                for args in [(42,),(41,"/state"),(41,"/paper-exit"),(41,"/snapshot","https://evil.invalid")]:
                    with self.assertRaises(urllib.error.HTTPError):send(*args)
            finally:srv.shutdown()
    def test_discord(self):
        try:import discord
        except ImportError:self.skipTest("Install discord.py to test interaction callbacks")
        from unittest.mock import AsyncMock
        async def check():
            d=dict(channel=100,owner=41,market=50,asset="BTC",refresh=AsyncMock())
            b=discord_panel(discord,d,"market").children[1]
            i=Mock();i.user.id=42;i.channel_id=100;i.message.id=50;i.response=AsyncMock()
            await b.callback(i);d["refresh"].assert_not_called()
            i.user.id=41;await b.callback(i)
            self.assertEqual(d["asset"],"XRP")
            d["refresh"].assert_awaited_once_with("market")
        asyncio.run(check())
