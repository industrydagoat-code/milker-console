"""Start one local instance and open Chrome only after successful HTTP checks."""
import argparse, errno, fcntl, http.client, json, os, shutil, subprocess, sys, threading, time
from pathlib import Path
from contextlib import closing

def check(port):
    with closing(http.client.HTTPConnection("localhost", port, timeout=3)) as c:
        def get(path):
            c.request("GET", path)
            r=c.getresponse()
            if r.status!=200:
                raise RuntimeError(f"{path} returned HTTP {r.status}")
            return r.read()
        if b"Quantum Computing Milker" not in get("/"):
            raise RuntimeError("Another application answered")
        for path in ("/ui.js","/style.css","/charts.js"):
            if not get(path):
                raise RuntimeError("Missing "+path)
        state=json.loads(get("/state"))
        if len(state["wallets"])!=5 or set(state["markets"])!={"BTC","ETH","SOL","XRP"}:
            raise RuntimeError("Incomplete engine state")
        return state

def show(port,auto):
    state=check(port)
    url=f"http://localhost:{port}/"
    print("READY",url,"PAPER" if state["paper"] else "MONITOR ONLY",flush=True)
    print("Five wallets loaded. Market freshness is shown separately in the dashboard.",flush=True)
    if auto and shutil.which("xdg-open"):
        try:
            subprocess.Popen(["xdg-open",url],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except OSError:
            print("Open the READY address manually in Chrome.")

def main():
    if sys.version_info < (3,10):
        sys.exit("Python 3.10 or newer required. Check python3 --version.")
    import app
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument("--no-open",action="store_true")
    p.add_argument("--db",type=Path,default=app.DEFAULT)
    p.add_argument("--port",type=int,choices=range(1024,65536),metavar="PORT")
    args=p.parse_args()
    db=args.db.expanduser().resolve()
    db.parent.mkdir(exist_ok=True,parents=True)
    pointer=Path(str(db)+".port")
    lock=open(str(db)+".lock","a")
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        print("Database already in use. Checking for a running dashboard.")
        for port in ([int(pointer.read_text())] if pointer.exists() else [])+[8765]:
            try:
                show(port,not args.no_open)
                return
            except Exception:
                pass
        sys.exit("Close the previous Milker process with Ctrl+C in its terminal, then retry. Keep the database.")
    previous=db.with_name(db.name+".before-board12")
    if db.is_file() and db.stat().st_size and not previous.exists():
        import store
        temp=previous.with_name(previous.name+"-"+str(time.time_ns()))
        try:
            store.backup(db,temp)
            temp.rename(previous)
            print("Verified pre-update history backup",previous,flush=True)
        finally:
            temp.unlink(missing_ok=True)
    for port in ([args.port] if args.port else [8080,8765,8000,8888,0]):
        try:
            server=app.ThreadingHTTPServer(("127.0.0.1",port),app.Handler)
            break
        except OSError as e:
            if e.errno!=errno.EADDRINUSE or args.port:
                raise
            print("Skipping busy port",port)
    with server:
        s=server.service=app.Service(db,True)
        # Keep SQLite writes on their owning thread.
        s.begin()
        port=server.server_port
        worker=threading.Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            pointer.write_text(str(port))
            show(port,not args.no_open)
            print("Keep this terminal open. Ctrl+C stops Milker. Data in",db,flush=True)
            def report():
                previous={}
                while True:
                    time.sleep(5)
                    for k,v in list(s.board_status.items()):
                        if previous.get(k)!=v.split("Updated")[0]:
                            print(k,v,flush=True);previous[k]=v.split("Updated")[0]
            threading.Thread(target=report,daemon=True).start()
            s.run(initialized=True)
        finally:
            server.shutdown()
            pointer.unlink(missing_ok=True)
            s.db.c.close()
            lock.close()

if __name__=="__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Milker stopped.")
    except Exception as e:
        print("START FAILED",type(e).__name__,str(e),file=sys.stderr)
        raise
