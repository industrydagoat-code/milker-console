"""Loopback-only HTTPS proxy target. Owner-only Telegram Mini App."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import parse_qsl
import json,time,hmac,os,re
from pathlib import Path
import boards

def valid(raw,token,owner,now):
    try:
        pairs=parse_qsl(raw,strict_parsing=True,max_num_fields=40)
        d=dict(pairs)
        if len(d)!=len(pairs) or not token or not owner:return False
        sig=d.pop("hash")
        body="\n".join(k+"="+v for k,v in sorted(d.items()))
        secret=hmac.digest(b"WebAppData",token.encode(),"sha256")
        return bool(hmac.compare_digest(sig,hmac.digest(secret,body.encode(),"sha256").hex())
                    and -15<=now-int(d["auth_date"])<=3600
                    and str(json.loads(d["user"])["id"])==str(owner))
    except (ValueError,TypeError,KeyError,OverflowError):return False

class Mobile(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def setup(self):
        super().setup()
        self.connection.settimeout(6)
    def reply(self,mime,body):
        self.send_response(200)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self' https://telegram.org; style-src 'unsafe-inline'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors https://web.telegram.org https://*.telegram.org")
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        path=self.path.split("?")[0]
        if path not in ("/","/mini.js"):return self.send_error(404)
        self.reply("text/html" if path=="/" else "application/javascript",Path(__file__).with_name("mini.html" if path=="/" else "mini.js").read_bytes())
    def do_POST(self):
        if self.path!="/snapshot":return self.send_error(404)
        if self.headers.get("Origin")!="https://"+self.server.domain:return self.send_error(403)
        length=self.headers.get("Content-Length","")
        if not re.fullmatch("[0-9]{1,5}",length) or not 1<=int(length)<=8192:return self.send_error(400)
        raw=self.rfile.read(int(length)).decode("utf8","replace")
        if not valid(raw,self.server.token,self.server.owner,time.time()):return self.send_error(403)
        self.reply("application/json",json.dumps(boards.public(self.server.service.state()),allow_nan=False).encode())
def serve(service,c):
    if os.getenv("MILKER_CHAT")!=c["tg"]:raise ValueError()
    with ThreadingHTTPServer(("127.0.0.1",8791),Mobile) as server:
        server.service=service;server.domain=c["domain"]
        server.token=os.environ["MILKER_TELEGRAM_TOKEN"];server.owner=c["tg"]
        service.board_status["Mini App"]="Local port 8791 · verify HTTPS separately"
        server.serve_forever()
