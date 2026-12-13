import sys,os,subprocess,time,sqlite3,json,signal
from pathlib import Path
from start import check
from paper import fresh
from store import backup,unpack
from app import DEFAULT as db
os.umask(0o077)
home=db.parent
home.mkdir(exist_ok=True,parents=True)
pointer=Path(str(db)+".port")
pidfile=home/"cloud.pid"
log=home/"cloud.log"
root=Path(__file__).resolve().parent
cmd=[sys.executable,"-B",str(root/"start.py"),"--no-open"]
def status():
    port=int(pointer.read_text())
    s=check(port)
    if not s["paper"]:sys.exit("Existing monitor only. Stop it first.")
    print("READY inside cloud browser only",f"http://localhost:{port}/","PAPER",s["run"],flush=True)
    print("Wallet count",len(s["wallets"]),"Frame",s["frame"]["ts"],"Error",s["error"])
    for a in s.get("active",s["markets"]):
        q=s["frame"]["quotes"].get(a)
        print(a,"FRESH" if fresh(q,time.time()) else "WAIT / STALE",s["frame"]["health"].get(a,{}).get("error",""))
    print("Never return localhost as the user's remote link. Use an authenticated private browser session.")
def validate(path):
    with sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True) as c:
        row=c.execute("select state from milker_state where id=1").fetchone()
        if not row:sys.exit("No saved cycle yet. Retry after the first market scan.")
        state=unpack(row[0])
        if len(state["wallets"])!=5:sys.exit("Incomplete wallet state")
        print("Saved run",state["run"],"wallets",len(state["wallets"]))
    c.close()
action=sys.argv[1] if len(sys.argv)>1 else "--cloud"
if action!="--test":os.environ["MILKER_BTC_ONLY"]="1"
import channels
if action=="--my-trades":os.execv(sys.executable,[sys.executable,"-B",str(root/"personal.py")])
if action in ("--scoreboard","--interactive","--repair"):
    import boards
    if pointer.exists():
        try:check(int(pointer.read_text()))
        except Exception:pass
        else:sys.exit("Stop Milker with Ctrl+C before changing boards.")
    channels.load()
    if action=="--scoreboard":boards.scoreboard()
    elif action=="--repair":boards.repair()
    else:boards.interactive()
    action="--local"
if action=="--boards":
    import boards
    channels.load()
    boards.setup()
    sys.exit()
if action=="--alerts":
    channels.setup()
    sys.exit()
if action in ("--cloud","--local","--quick","--check"):
    import boards,delivery,alerts
    channels.load()
    if action=="--check":
        delivery.inspect(alerts.routes())
        sys.exit()
    if action=="--quick":
        if pointer.exists():
            try:check(int(pointer.read_text()))
            except Exception:pass
            else:sys.exit("Stop the previous Milker server with Ctrl+C first, then retry.")
        boards.quick()
        action="--local"
    if boards.CFG.exists():os.environ["MILKER_ROUTING"]=json.loads(boards.CFG.read_text()).get("routing","quiet")
if action=="--cloud":
    if pointer.exists():
        try:
            status()
            sys.exit()
        except Exception:pass
    with log.open("ab") as out:
        proc=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=out,stderr=out,start_new_session=True)
    for i in range(100):
        time.sleep(.15)
        try:status()
        except Exception:
            if proc.poll() is not None: break
            continue
        if proc.poll() is None:pidfile.write_text(str(proc.pid))
        print("Log",log)
        break
    else:sys.exit("Startup timeout. Inspect "+str(log))
    if proc.poll() not in (None,0):sys.exit(log.read_text()[-800:])
elif action=="--status":
    try:status()
    except Exception as e:sys.exit("Dashboard unreachable. Run --cloud again. "+str(e))
elif action=="--stop":
    pid=int(pidfile.read_text())
    args=Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
    if pid<=1 or len(args)<5 or args[2]!=os.fsencode(root/"start.py") or args[3]!=b"--no-open":sys.exit("Cannot confirm cloud process")
    os.kill(pid,signal.SIGINT)
    for i in range(120):
        if not pointer.exists():break
        time.sleep(.2)
    if pointer.exists():sys.exit("Shutdown pending. Check cloud.log.")
    print("Stopped")
elif action=="--export":
    dest=Path("Milker-Memory-"+str(time.time_ns())+".sqlite")
    validate(db)
    backup(db,dest)
    validate(dest)
    print("Verified backup",dest.resolve())
elif action=="--restore":
    src=Path(sys.argv[2])
    validate(src)
    if db.exists() or pointer.exists():sys.exit("Existing history protected. Restore only into a fresh home.")
    backup(src,db)
    validate(db)
elif action=="--test":
    subprocess.run([sys.executable,"-B","-m","unittest","discover"],cwd=root,check=True)
    subprocess.run([sys.executable,"-B","audit.py"],cwd=root,check=True)
elif action=="--local":
    os.execv(sys.executable,cmd[:-1])
else:sys.exit("Use --cloud, --status, --stop, --export, --restore FILE, --test or --local")
