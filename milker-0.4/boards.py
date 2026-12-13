"""Read-only mobile surfaces. Never export the desktop snapshot or its cash-out token."""
import score
import os,time,json,threading,tempfile,getpass,re,hashlib,urllib.request,urllib.error
from pathlib import Path
from paper import fresh
from market import ACTIVE as ASSETS
HOME=Path.home()/".milker04"
CFG=HOME/"boards.json"
VIEWS=["Signals","Bots","Challenge","Positions","Performance","Brain","Health","Alerts"]
BUTTONS=[list(ASSETS),["Market","Signals","Bots","Challenge"],VIEWS[3:]]
def save(path,value):
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile("w",dir=path.parent,delete=False) as f:json.dump(value,f)
    os.replace(f.name,path)

def setup():
    print("Boards are optional. Enter YES to enable each service. Previous board settings will be replaced. Alert settings stay separate.")
    c={}
    if input("Telegram boards for the paired private chat? ").strip().upper()=="YES":
        token=os.getenv("MILKER_TELEGRAM_TOKEN","")
        chat=os.getenv("MILKER_CHAT","")
        if not chat.isdigit() or not re.fullmatch(r"\d+:[\w-]+",token):raise SystemExit("Run --alerts first. Pair a private Telegram user.")
        c["tg"]=chat
        host=input("Optional HTTPS Mini App hostname only, e.g. desk.example.org. Blank skips hosting. ").strip().lower()
        if host:
            if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+",host):raise SystemExit("Invalid domain")
            c["domain"]=host
            save_caddy(host)
    if input("Discord interactive boards in a PRIVATE channel? ").strip().upper()=="YES":
        try:import discord
        except ImportError:raise SystemExit("Install discord.py in your virtual environment first. See QUICKSTART.md.")
        c["bot"]=getpass.getpass("Discord bot token (hidden) ").strip()
        c["channel"]=input("Private channel ID ").strip()
        c["owner"]=input("Your Discord user ID ").strip()
        if not c["bot"] or not all(c[k].isdigit() for k in ("channel","owner")):raise SystemExit("Missing credentials")
    c["routing"]="calls" if input("Type calls to enable alert messages on saved routes, Enter for boards only. ").strip().lower()=="calls" else "quiet"
    if input("Save and allow these boards to post at next launch? Type YES ").strip().upper()!="YES":return
    save(CFG,c)
    print("Saved. Restart the paper process. To disable all boards repeat --boards, skip both and save.")
def save_caddy(host):
    HOME.mkdir(exist_ok=True,parents=True)
    (HOME/"Caddyfile").write_text(host+" {\n  reverse_proxy 127.0.0.1:8791\n}\n")
def clock(t):return time.strftime("%H:%M:%S",time.gmtime(t))
def cash(n):return "—" if n is None else ("-" if n<0 else "")+f"${abs(n)/100:.2f}"
def num(n):return "—" if n is None else f"{float(n):,.5f}".rstrip("0").rstrip(".")
def public(s):
    t=s["now"];f=s["frame"];out=dict(now=t,markets={},run=s["run"],wallets=[],calls=[],alerts=[])
    out["scores"]=s.get("directions",{})
    for a in ASSETS:
        q=s.get("latestBook",f["quotes"].get(a)) if a=="BTC" else f["quotes"].get(a);m=s["markets"][a];d=s.get("desk",{}).get(a,{})
        live=bool(not s["error"] and fresh(q,t) and t-q["ts"]+max(q.get("lag",0),0)<=3)
        spot=m.get("spot") if 0<=t-m.get("spotTime",0)<=5 else None
        strike=float(q["strike"]) if live and q.get("strike") is not None else None
        p=d.get("position")
        out["markets"][a]=dict(live=live,spot=spot,strike=strike,
            gap=spot-strike if spot is not None and strike is not None else None,
            end=q["end"] if live else None,up=q["s"]/10 if live else None,down=(1000-q["b"])/10 if live else None,
            quoteTime=q["ts"] if live else None,ticks=m.get("ticks",[])[-70:] if spot else [],
            side=d.get("side",""),last=d.get("last","WAIT"),time=d.get("time",0),
            net=d.get("net",0),wins=d.get("wins",0),n=d.get("n",0),
            mark=d.get("mark") if live and p and q["ticker"]==p["ticker"] else None)
    for w in s["wallets"]:
        p=w["position"]
        out["wallets"].append({k:w.get(k) for k in ("name","available","reserved","pnl","mode","volume","credit","studyScore","trades","wins","losses")}|dict(position=p["ticker"] if p else None,legs=[dict(a=l["a"],side=l["side"],hit=l.get("hit")) for l in w.get("study",{}).get("legs",[])]))
    out["calls"]=[{k:r.get(k) for k in ("ts","a","kind","text","words","track","ask","remaining")} for r in s.get("deskLog",[])[:8] if r["a"] in ASSETS]
    out["alerts"]=[{k:r.get(k) for k in ("ts","a","kind","text","words","track","ask","remaining")} for r in s["alerts"][:6]]
    return out
def board(d,v="Market",a="BTC"):
    t=d["now"];w=d["wallets"];m=d["markets"]
    if not m:return "MILKER · PAPER ONLY · Waiting for a market"
    a=a if a in m else "BTC";q=m[a]
    sec=max(0,int(q["end"]-t)) if q["live"] else 0
    countdown=f"◷ {sec//60:02d}:{sec%60:02d} remaining · snapshot" if q["live"] else "⚠ Waiting for fresh contract quotes"
    rows=["MILKER  /  "+v.upper()+"  ·  PAPER ONLY",countdown]
    recent=next((r for r in d["calls"] if r["a"]==a and 0<=t-r["ts"]<25),None)
    action=(" ".join(recent.get("words") or [recent["kind"]]) if recent else "Watching · no new call") if q["live"] else "Paused"
    if v=="Market":
        rows+=["",f"₿  {a}  ·  15 MIN", "Coinbase   $"+num(q["spot"])+"   /   Strike   $"+num(q["strike"]),
               "Indicative gap   "+("—" if q["gap"] is None else f"{q['gap']:+,.2f} USD"),"",
               "▲  UP    "+num(q["up"])+"¢        ▼  DOWN    "+num(q["down"])+"¢   · asks"]
        if q["live"]:
            fills=min(12,max(0,round(q["up"]*.12)))
            rows+=["▰"*fills+"▱"*(12-fills)+"  UP price", "Quote age %.1fs"%max(0,t-q["quoteTime"])]
        rows+=["","◉  "+action,"Spot is indicative. Prices are in cents."]
    elif v=="Signals":
        rows+=["","◉  "+action]
        if recent and q["live"]:rows+=[recent["text"]]
        rows+=["","DIRECTION AT SETTLEMENT"]
        for label in ("BUY UP","BUY DOWN","SCOUT UP","SCOUT DOWN"):
            rows.append(label+"   "+score.summary(d.get("scores",{}),label))
        rows+=["Forecast confidence · uncalibrated","","RECENT CALLS"]
        rows += [f"{max(0,int(t-x['ts']))}s ago  ·  "+" ".join(x.get("words") or [x["kind"]]) for x in d["calls"][:3]] or ["Waiting for first call"]
        rows+=["Closed paper net  "+cash(q["net"])]
    elif v=="Bots":
        for x in w[:4]:rows+=[x["name"]+record13(x)+" · "+x["mode"]+" · "+cash(x["available"])+" cash",legs(x)]
    elif v=="Challenge":
        x=w[4];rows+=[x["mode"]+record13(x),"Cash "+cash(x["available"])+" · saved "+cash(x["reserved"]),"Volume "+cash(x["volume"])+" / $25","Simulated credit "+cash(x["credit"]),"Net "+cash(x["pnl"])]
    elif v=="Positions":rows +=[x["name"]+" · "+(x["position"] or "Flat") for x in w]
    elif v=="Performance":rows +=[x["name"]+record13(x)+" · "+cash(x["pnl"])+" net · "+str(x["trades"])+" closed" for x in w]
    elif v=="Brain":rows+=["Desk · profitable closes / total"]+[k+"  "+str(x["wins"])+" / "+str(x["n"]) for k,x in m.items()]+["Historical results only. No validated odds."]
    elif v=="Health":rows+=["Run "+d["run"]]+[k+" · "+("fresh "+clock(x["quoteTime"]) if x["live"] else "stale or waiting") for k,x in m.items()]
    elif v=="Alerts":rows+=[str(max(0,int(t-x["ts"])))+"s ago · "+x["a"]+" · "+x["kind"]+" "+x["text"] for x in d["alerts"]] or ["Waiting for alerts"]
    return "\n".join(x for x in rows if x)[:1850]
def legs(w):
    return "  ".join(l["a"]+" "+("↓" if l["side"] else "↑")+("…" if l["hit"] is None else "✓" if l["hit"] else "×") for l in w["legs"])

class Telegram:
    def __init__(self,s,c):
        self.s=s;self.c=c;self.chat=int(c["tg"]);self.token=os.environ["MILKER_TELEGRAM_TOKEN"]
        if str(self.chat)!=os.getenv("MILKER_CHAT"):raise ValueError("Re-pair private chat")
        self.path=HOME/("tg-"+hashlib.sha256((self.token+c["tg"]).encode()).hexdigest()[:20]+".json")
        self.db=json.loads(self.path.read_text()) if self.path.exists() else {}
        self.a=self.db.get("asset","BTC");self.v=self.db.get("view","Signals")
    def api(self,method,**kw):
        req=urllib.request.Request("https://api.telegram.org/bot"+self.token+"/"+method,data=json.dumps(kw).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=14) as r:return json.load(r)["result"]
    def keyboard(self):
        keys=[[{"text":x} for x in group] for group in BUTTONS]
        if self.c.get("domain"):keys.append([{"text":"Open Milker","web_app":{"url":"https://"+self.c["domain"]+"/"}}])
        return dict(keyboard=keys,is_persistent=True,resize_keyboard=True)
    def update(self,key,new=False):
        v="Market" if key=="market" else self.v
        data=dict(chat_id=self.chat,text=board(public(self.s.state()),v,self.a),reply_markup={"inline_keyboard":[[{"text":x,"callback_data":x} for x in g] for g in ([list(ASSETS),["Refresh"]] if key=="market" else [VIEWS[:4],VIEWS[4:]])]})
        old=self.db.get(key)
        if old and not new:
            try:
                self.api("editMessageText",message_id=old,**data)
                return
            except urllib.error.HTTPError as e:
                msg=e.read().lower()
                if b"message is not modified" in msg:return
                if b"message to edit not found" not in msg:raise
        self.db[key]=self.api("sendMessage",disable_notification=True,**data)["message_id"]
        save(self.path,self.db)
        if old and new:
            try:self.api("deleteMessage",chat_id=self.chat,message_id=old)
            except Exception:pass
    def menu(self):
        self.api("sendMessage",chat_id=self.chat,text="Milker • choose a board below. A shortcut brings it down here.",reply_markup=self.keyboard())
        self.db["menu"]=self.c.get("domain","-")
        save(self.path,self.db)
    def handle(self,u):
        cb=u.get("callback_query");msg=cb.get("message",{}) if cb else u.get("message",{})
        if msg.get("chat",{}).get("type")!="private" or msg["chat"]["id"]!=self.chat or (cb or msg).get("from",{}).get("id")!=self.chat:return
        if cb:self.api("answerCallbackQuery",callback_query_id=cb["id"])
        x=cb.get("data","") if cb else msg.get("text","").lstrip("/").title()
        if x.upper() in ASSETS:x=x.upper()
        if x in ("Start","Dashboard","Menu"):
            self.menu()
            return
        if x in ASSETS:self.a=self.db["asset"]=x
        elif x in VIEWS:self.v=self.db["view"]=x
        elif x not in ("Market","Refresh"):return
        save(self.path,self.db)
        self.update("info" if x in VIEWS else "market",not cb)
    def run(self):
        next_at=0
        while True:
            try:
                if self.db.get("menu")!=self.c.get("domain","-"):
                    self.menu()
                    time.sleep(1.1)
                if time.monotonic()>=next_at:
                    self.update("market");time.sleep(1.1);self.update("info")
                    next_at=time.monotonic()+7
                    self.s.board_status["Telegram board"]="Updated "+clock(time.time())
                updates=self.api("getUpdates",offset=self.db.get("offset",0),timeout=2,allowed_updates=["message","callback_query"])
                for u in updates:
                    self.db["offset"]=u["update_id"]+1
                    save(self.path,self.db)
                    if time.time()-u.get("message",{}).get("date",time.time())<120:self.handle(u)
            except Exception as e:
                self.s.board_status["Telegram board"]=type(e).__name__+" · retrying"
                delay=10
                if getattr(e,"code",0)==429:delay=60
                time.sleep(delay)

def discord_panel(discord,controller,which):
    view=discord.ui.View(timeout=None)
    for n,label in enumerate(list(ASSETS)+["Refresh"] if which=="market" else VIEWS):
        b=discord.ui.Button(label=label,custom_id="milker:"+which+":"+label,row=n//4,style=discord.ButtonStyle.primary if label==controller.get("asset") or label==controller.get("view") else discord.ButtonStyle.secondary)
        async def click(interaction,x=label):
            if interaction.user.id!=controller["owner"] or interaction.channel_id!=controller["channel"] or interaction.message.id!=controller.get(which):
                await interaction.response.send_message("Private Milker controls.",ephemeral=True)
                return
            await interaction.response.defer()
            if x in ASSETS:controller["asset"]=x
            if x in VIEWS:controller["view"]=x
            await controller["refresh"](which)
        b.callback=click
        view.add_item(b)
    return view

def discord_run(service,c):
    import asyncio,discord
    class Client(discord.Client):
        async def setup_hook(self):
            path=HOME/("discord-"+str(self.user.id)+"-"+c["channel"]+".json")
            d=json.loads(path.read_text()) if path.exists() else {}
            d.update(owner=int(c["owner"]),channel=int(c["channel"]))
            d.setdefault("asset","BTC");d.setdefault("view","Signals")
            lock=asyncio.Lock()
            async def refresh(which):
                async with lock:
                    channel=self.get_partial_messageable(d["channel"])
                    v="Market" if which=="market" else d["view"]
                    content=board(public(service.state()),v,d["asset"])
                    kw=dict(content=content,view=discord_panel(discord,d,which),allowed_mentions=discord.AllowedMentions.none())
                    if which in d:
                        try:await channel.get_partial_message(d[which]).edit(**kw)
                        except discord.NotFound:d.pop(which)
                    if which not in d:
                        m=await channel.send(**kw,silent=True)
                        d[which]=m.id
                    save(path,{k:v for k,v in d.items() if k!="refresh"})
            d["refresh"]=refresh
            async def loop():
                await self.wait_until_ready()
                while not self.is_closed():
                    try:
                        for name in ("market","info"):await refresh(name)
                        service.board_status["Discord board"]="Updated "+clock(time.time())
                    except Exception as e:service.board_status["Discord board"]=type(e).__name__+" · retrying"
                    await asyncio.sleep(15)
            self.worker=asyncio.create_task(loop())
    Client(intents=discord.Intents.none()).run(c["bot"],log_handler=None)

def launch(service):
    if not CFG.exists():
        service.board_status["Chat boards"]="Off · run --scoreboard for Discord"
        return
    c=json.loads(CFG.read_text())
    def start(label,fn):
        def work():
            try:fn()
            except Exception as e:service.board_status[label]=type(e).__name__+" · check configuration"
        service.board_status[label]="Starting"
        threading.Thread(target=work,daemon=True).start()
    if c.get("tg"):
        start("Telegram board",lambda:Telegram(service,c).run())
        if c.get("domain"):
            import mobile
            start("Mini App",lambda:mobile.serve(service,c))
    if not c.get("hook") and not c.get("bot"):
        service.board_status["Discord board"]="Off · run --scoreboard"
    if c.get("hook"):start("Discord board",lambda:webhook(service))
    if c.get("bot"):start("Discord board",lambda:discord_run(service,c))

def webhook(service):
    import delivery,alerts
    url=alerts.routes()["Discord"][0]
    path=HOME/("hook-"+hashlib.sha256(url.encode()).hexdigest()[:20]+".json")
    ids=json.loads(path.read_text()) if path.exists() else {}
    while True:
        try:
            d=public(service.state())
            for k,content in [("market",board(d,"Market")),("signals",board(d,"Signals"))]:
                payload={"content":content,"allowed_mentions":{"parse":[]}}
                if ids.get(k):
                    try:delivery.request(url+"/messages/"+str(ids[k]),payload,"PATCH")
                    except urllib.error.HTTPError as exc:
                        if exc.code!=404:raise
                        meta,_=delivery.request(url)
                        if not meta.get("channel_id") or str(meta["channel_id"])!=str(ids.get("channel")):raise
                        ids.pop(k)
                if not ids.get(k):
                    item,_=delivery.request(url+"?wait=true",payload|{"flags":4096})
                    ids[k]=item["id"];ids["channel"]=item.get("channel_id")
                    save(path,ids)
            service.board_status["Discord board"]="Updated · channel "+str(ids.get("channel",""))+" "+clock(time.time())
            time.sleep(10)
        except Exception as e:
            service.board_status["Discord board"]=delivery.error(e)
            if getattr(e,"code",0) in (401,403,404):return
            time.sleep(60)

def quick():
    import alerts,delivery
    routes=alerts.routes()
    if not routes:raise SystemExit("No saved routes. Run --alerts first.")
    old=json.loads(CFG.read_text()) if CFG.exists() else {}
    c={}
    if "Telegram" in routes and os.getenv("MILKER_CHAT","").isdigit():
        if input("Start two updating boards in your paired Telegram private chat? [yes/no] ").strip().lower()=="yes":
            c["tg"]=os.environ["MILKER_CHAT"]
            if old.get("tg")==c["tg"] and old.get("domain"):c["domain"]=old["domain"]
    if "Discord" in routes:
        delivery.inspect(routes)
        if input("Send ONE Discord test to this webhook now? [yes/no] ").strip().lower()=="yes":
            delivery.test({"Discord":routes["Discord"]})
        if input("Post two updating read-only cards to this Discord channel? [yes/no] ").strip().lower()=="yes":
            c["hook"]=True
    if old.get("bot") and not c.get("hook") and input("Keep existing Discord interactive bot? [yes/no] ").strip().lower()=="yes":
        for key in ("bot","owner","channel"):c[key]=old[key]
    c["routing"]="calls" if input("Callout messages to ALL saved routes? Type calls to enable, or Enter for boards only. ").strip().lower()=="calls" else "quiet"
    save(CFG,c)
    print("Saved. Push policy:",c["routing"],"• board status appears in Health.")

def scoreboard():
    import alerts,delivery
    c=json.loads(CFG.read_text()) if CFG.exists() else {}
    if c.get("bot"):raise SystemExit("Interactive bot already configured. Check Health instead.")
    route=alerts.routes().get("Discord")
    if not route:raise SystemExit("Missing webhook. Run --alerts first.")
    try:meta,_=delivery.request(route[0])
    except Exception as exc:raise SystemExit(delivery.error(exc))
    channel=meta.get("channel_id")
    if not channel:raise SystemExit("No webhook channel confirmed.")
    print("Saved Discord webhook · channel ID",channel)
    if input("Publish two updating cards to this private channel? Type YES ").strip().upper()!="YES":
        raise SystemExit("Cancelled. No settings changed.")
    c["hook"]=True
    if c.get("routing")!="calls":
        print("Saved alert routes",", ".join(alerts.routes()))
        if input("Type calls for callout messages on those routes, or Enter to keep current settings ").strip().lower()=="calls":c["routing"]="calls"
    save(CFG,c)
    print("Discord scoreboard enabled. Existing Telegram and callout choices preserved.")

def interactive():
    """Enable a Discord bot independently from the paired Telegram chat."""
    try:import discord
    except ImportError:raise SystemExit("Use the private Python environment with discord.py. See QUICKSTART.md.")
    c=json.loads(CFG.read_text()) if CFG.exists() else {}
    print("Interactive Discord replaces the updating webhook cards. Existing alert delivery stays unchanged.")
    token=getpass.getpass("Discord bot token (hidden) ").strip()
    channel=input("Private channel ID ").strip()
    owner=input("Your Discord user ID ").strip()
    if not token or not channel.isdigit() or not owner.isdigit():raise SystemExit("Missing bot token or IDs. Nothing saved.")
    if input("Allow the bot to post in channel "+channel+"? Type YES ").strip().upper()!="YES":raise SystemExit("Cancelled.")
    c.pop("hook",None)
    c.update(bot=token,channel=channel,owner=owner)
    save(CFG,c)

def repair():
    import alerts,delivery
    c=json.loads(CFG.read_text()) if CFG.exists() else {}
    routes=alerts.routes()
    choices=[]
    if "Discord" in routes and not c.get("bot"):
        try:
            meta,_=delivery.request(routes["Discord"][0])
            if meta.get("channel_id"):
                print("Discord channel ID",meta["channel_id"])
                choices.append("Discord")
        except Exception as e:print("Discord",delivery.error(e))
    if "Telegram" in routes and os.getenv("MILKER_CHAT","").isdigit():
        print("Telegram private chat",os.getenv("MILKER_CHAT"))
        choices.append("Telegram")
    if not choices:raise SystemExit("No verified webhook or paired chat. Use --alerts to update credentials.")
    print("New cards and callout messages for",", ".join(choices))
    if input("Confirm these private destinations by typing YES ").strip().upper()!="YES":raise SystemExit("Cancelled.")
    if "Discord" in choices:
        c["hook"]=True
        url=routes["Discord"][0]
        path=HOME/("hook-"+hashlib.sha256(url.encode()).hexdigest()[:20]+".json")
        if path.exists():path.rename(path.with_suffix(".previous"))
    if "Telegram" in choices:
        c["tg"]=os.environ["MILKER_CHAT"]
        path=HOME/("tg-"+hashlib.sha256((os.environ["MILKER_TELEGRAM_TOKEN"]+c["tg"]).encode()).hexdigest()[:20]+".json")
        if path.exists():
            data=json.loads(path.read_text())
            for k in ("market","info"):data.pop(k,None)
            data["view"]="Signals"
            save(path,data)
    if set(choices)==set(routes):c["routing"]="calls"
    else:print("Keeping prior notification settings because some channels were not verified.")
    save(CFG,c)

def record13(w):
    a,b=w["wins"],w["losses"]
    return f" · W {a}  L {b}  BE {w['trades']-a-b}"
