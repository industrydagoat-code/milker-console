"""Local webhook diagnostics. Never report the token or webhook URL."""
import json, urllib.request, urllib.error, os, time
def error(e):
    if isinstance(e,urllib.error.HTTPError):
        return "HTTP %s · "%e.code+{400:"payload or channel requires thread",401:"invalid credentials",403:"permission denied or blocked",404:"webhook or message missing",429:"rate limited"}.get(e.code,"provider error")
    return type(e).__name__+" · check network"
def request(url,payload=None,method=None):
    req=urllib.request.Request(url,data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Content-Type":"application/json","User-Agent":"DiscordBot (https://discord.com/developers/docs, 0.8)"},method=method)
    with urllib.request.urlopen(req,timeout=8) as r:
        raw=r.read()
        return (json.loads(raw) if isinstance(raw,bytes) and raw else {}),r.status
def send(name,route,text):
    url,data,field=route
    if name=="Discord":
        url+="?wait=true"
        data=data|{"allowed_mentions":{"parse":[]}}
    d,status=request(url,data|{field:text})
    if name=="Discord":
        if not d.get("id"):return f"HTTP {status} · message unconfirmed"
        return f"HTTP {status} · channel {d.get('channel_id')} · message {d['id']}"
    return f"HTTP {status} · "+("accepted" if d.get("ok") else "unconfirmed")
def test(routes):
    for name,route in routes.items():
        try:print(name,send(name,route,"Milker • connection test • paper only"))
        except Exception as e:print(name,error(e))
def inspect(routes):
    if "Discord" not in routes:
        print("Discord webhook is missing or incorrectly formatted.");return
    try:
        d,_=request(routes["Discord"][0])
        print("Discord webhook verified. Server ID",d.get("guild_id"),"channel ID",d.get("channel_id"))
    except Exception as e:print("Discord lookup",error(e))
