"""Optional, local, one-shot BTC fill review. No secrets in app state or database."""
import base64,getpass,http.client,json,os,re,subprocess,tempfile,time,urllib.parse
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
import legs

PATH="/trade-api/v2/portfolio/fills"

def sign(key,stamp):
    def run(*args):
        return subprocess.run(["openssl",*args],check=True,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=8).stdout
    pub=run("pkey","-in",str(key),"-pubout","-outform","DER")
    with tempfile.TemporaryDirectory() as tmp:
        data=Path(tmp)/"request"
        data.write_bytes((stamp+"GET"+PATH).encode("ascii"))
        if pub.startswith(bytes.fromhex("302a300506032b6570032100")):
            sig=run("pkeyutl","-sign","-rawin","-inkey",str(key),"-in",str(data))
        else:
            sig=run("dgst","-sha256","-sign",str(key),"-sigopt","rsa_padding_mode:pss","-sigopt","rsa_pss_saltlen:digest",str(data))
    return base64.b64encode(sig).decode()

def fills(kid,key):
    cursor=""
    for _ in range(5):
        stamp=str(time.time_ns()//1000000)
        headers={"KALSHI-ACCESS-KEY":kid,"KALSHI-ACCESS-TIMESTAMP":stamp,"KALSHI-ACCESS-SIGNATURE":sign(key,stamp)}
        c=http.client.HTTPSConnection("external-api.kalshi.com",timeout=15)
        try:
            c.request("GET",PATH+"?"+urllib.parse.urlencode(dict(limit=100,cursor=cursor)),headers=headers)
            r=c.getresponse()
            if r.status!=200:raise SystemExit("Fill review failed · HTTP "+str(r.status)+". Check the key ID, permission and system clock.")
            data=json.loads(r.read())
        finally:c.close()
        yield from data["fills"]
        cursor=data.get("cursor")
        if not cursor:break

def summarize(rows,outcomes):
    votes=defaultdict(set);count=0;fees=Decimal(0);missing=0
    for f in rows:
        k=f["ticker"]
        if not k.startswith("KXBTC15M-"):continue
        count+=1
        if f.get("fee_cost") is None:missing+=1
        else:fees+=Decimal(str(f["fee_cost"]))
        if f.get("action")=="buy" and f.get("side") in ("yes","no"):
            votes[k].add(f["side"])
    lines=[f"BTC 15m fills {count} · known fees ${fees:f} · fees missing {missing}"]
    for s,label in [("yes","UP"),("no","DOWN")]:
        selected=[k for k,v in votes.items() if v=={s}]
        scored=[outcomes[k] for k in selected if outcomes.get(k) in ("yes","no")]
        lines.append(f"{label} · {scored.count(s)} correct of {len(scored)} finalized markets · {len(selected)-len(scored)} unscored")
    lines.append(f"Both sides bought, excluded · {sum(len(v)>1 for v in votes.values())}")
    return lines

def main():
    import shutil
    if not shutil.which("openssl"):raise SystemExit("Install OpenSSL 3 first.")
    home=Path.home()/".milker04";home.mkdir(mode=0o700,exist_ok=True)
    path=home/"private-btc-review.json"
    print("Local review only · up to 500 recent fills per request run. Use a read-only key. Private key stays on this computer.")
    kid=getpass.getpass("Kalshi key ID (hidden) ").strip()
    key=Path(getpass.getpass("Path to your private PEM file in Linux files (hidden) ").strip()).expanduser()
    if not re.fullmatch("[A-Za-z0-9_-]{8,128}",kid):raise SystemExit("Invalid ID format.")
    if not key.is_file() or key.stat().st_mode&0o077:raise SystemExit("Use a private Linux file with owner-only permissions (chmod 600).")
    data=json.loads(path.read_text()) if path.exists() else {"fills":{},"results":{}}
    import hashlib
    owner=hashlib.sha256(kid.encode()).hexdigest()
    if data.setdefault("owner",owner)!=owner:raise SystemExit("Different key ID. Keep separate review files.")
    for f in fills(kid,key):
        k=f.get("market_ticker") or f.get("ticker","")
        if not k.startswith("KXBTC15M-") or not f.get("fill_id"):continue
        data["fills"][f["fill_id"]]={x:f.get(x) for x in ("action","side","count_fp","fee_cost","created_time","yes_price_dollars","no_price_dollars")}|{"ticker":k}
    outcomes=data["results"]
    pending=list(dict.fromkeys(f["ticker"] for f in data["fills"].values() if f["ticker"] not in outcomes))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as pool:
        jobs={k:pool.submit(legs.fetch,k) for k in pending[:12]}
        for k,future in jobs.items():
            try:outcome=future.result().get("result")
            except Exception:continue
            if outcome:outcomes[k]=outcome
    with tempfile.NamedTemporaryFile(mode="w",dir=home,delete=False) as tmp:json.dump(data,tmp)
    os.replace(tmp.name,path)
    print(*summarize(data["fills"].values(),outcomes),sep="\n")
    print("One vote per market by buy side only. Exits and intent are unknown. This does not measure profit. Local history:",path)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,subprocess.SubprocessError,http.client.HTTPException,KeyError) as exc:raise SystemExit("Review failed · "+type(exc).__name__+". Check OpenSSL, PEM format, and network.")
