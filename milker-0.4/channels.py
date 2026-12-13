"""Local setup only. Never put tokens into HTTP dashboard state or exported memory."""
import delivery
import json, os, getpass, secrets, tempfile, urllib.request
from pathlib import Path
from alerts import routes

CONFIG=Path.home()/".milker04"/"channels.json"
KEYS=("MILKER_DISCORD","MILKER_TELEGRAM_TOKEN","MILKER_CHAT","MILKER_PRIORITY")
def load():
    if CONFIG.exists():
        for k,v in json.loads(CONFIG.read_text()).items():
            if k in KEYS: os.environ.setdefault(k,v)

def setup():
    print("Local outgoing alerts. Enter keeps a value. A single dash removes it.")
    cfg=json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    def ask(key,label):
        value=getpass.getpass(label+" (hidden) ").strip()
        if value=="-": cfg.pop(key,None)
        elif value: cfg[key]=value
    ask(KEYS[0],"Discord webhook URL")
    ask(KEYS[1],"Telegram bot token")
    if KEYS[1] in cfg:
        ask(KEYS[2],"Telegram chat ID or type pair for a private chat")
        if cfg.get(KEYS[2])=="pair":
            code="Milker-"+secrets.token_hex(5)
            input("Send "+code+" in a private message to your Telegram bot, then press Enter here. ")
            try:
                with urllib.request.urlopen("https://api.telegram.org/bot"+cfg[KEYS[1]]+"/getUpdates",timeout=12) as r:
                    msgs=[u.get("message",{}) for u in json.load(r)["result"]]
                cfg[KEYS[2]]=str(next(m["chat"]["id"] for m in msgs if m.get("text")==code and m["chat"]["type"]=="private"))
            except Exception:
                raise SystemExit("Pairing failed. Check the message and token or enter chat ID manually. No settings changed.")
    else:cfg.pop(KEYS[2],None)
    priority=input("Minimum priority 1 all, 2 standard, 3 urgent [2] ").strip() or "2"
    if priority not in ("1","2","3"):raise SystemExit("Invalid priority")
    cfg[KEYS[3]]=priority
    for k in KEYS:os.environ.pop(k,None)
    os.environ.update(cfg)
    active=routes()
    if (KEYS[0] in cfg and "Discord" not in active) or (KEYS[1] in cfg and "Telegram" not in active):
        raise SystemExit("Invalid credentials format or missing chat ID. Nothing saved.")
    CONFIG.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile("w",dir=CONFIG.parent,delete=False) as f:
        json.dump(cfg,f)
    os.replace(f.name,CONFIG)
    print("Saved locally with private file permissions. Restart Milker. Channels:",", ".join(active) or "none")
    if active and input("Send one real test to each listed channel? Type yes to send. ").strip().lower()=="yes":
        delivery.test(active)
    else:print("Test skipped. No messages sent.")
