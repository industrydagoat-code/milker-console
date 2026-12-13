import desk
from alerts import important
"""Versioned Milker-only database. No in-place conversion of unknown schemas."""

import lab
import sqlite3, json, time, gzip
from pathlib import Path
from contextlib import closing


def pack(x):
    return gzip.compress(
        json.dumps(x, separators=(",", ":"), allow_nan=False).encode(), 1
    )


def unpack(blob):
    return json.loads(gzip.decompress(blob))


def backup(src, dest):
    src = Path(src).resolve()
    dest = Path(dest)
    if not src.is_file():
        raise ValueError("source missing")
    dest.touch(mode=0o600, exist_ok=False)
    with (
        closing(sqlite3.connect(src.as_uri() + "?mode=ro", uri=True)) as a,
        closing(sqlite3.connect(dest)) as b,
    ):
        a.backup(b)
        if b.execute("pragma integrity_check").fetchone()[0] != "ok":
            raise ValueError("corrupt archive")


class Store:
    def __init__(self, path):
        p = self.path = Path(path)
        p.parent.mkdir(exist_ok=True, parents=True)
        c = self.c = sqlite3.connect(p, timeout=5)
        tables = {
            x[0] for x in c.execute("select name from sqlite_master where type='table'")
        }
        version = c.execute("pragma user_version").fetchone()[0]
        if tables and ("milker_state" not in tables or version not in (1, 2)):
            c.close()
            raise ValueError("use a fresh Milker path")
        if version == 1:
            backup(p, str(p) + ".before2-" + str(time.time_ns()))
        c.executescript("""pragma journal_mode=WAL;
        BEGIN;
        CREATE TABLE IF NOT EXISTS milker_state(id integer primary key, state blob);
        CREATE TABLE IF NOT EXISTS frames(ts real primary key,evidence blob);
        CREATE TABLE IF NOT EXISTS events(ts real,bot integer,action text,asset text,payload blob);
        CREATE INDEX IF NOT EXISTS ix_events on events(ts);
        CREATE TABLE IF NOT EXISTS experiments(ts real,payload blob);
        CREATE TABLE IF NOT EXISTS alerts(ts real, payload blob);
        CREATE TABLE IF NOT EXISTS tape(id text primary key,ts real);
        CREATE INDEX IF NOT EXISTS tape_ts on tape(ts);
        PRAGMA user_version=2;
        COMMIT;""")

    def state(self):
        r = self.c.execute("select state from milker_state where id=1").fetchone()
        return unpack(r[0]) if r else None

    def record(self, brain, frame, radar, prints, spot, enabled=True):
        c = self.c
        t = frame["ts"]
        # Evidence precedes decisions. Commit both with the durable wallet checkpoint.
        with c:
            c.execute("insert into frames values(?,?)", (t, pack(frame)))
            unique = [
                (a, v)
                for a, v in prints
                if c.execute(
                    "insert or ignore into tape values(?,?)",
                    (v["ticker"] + v["id"], v["ts"]),
                ).rowcount
            ]
            c.execute("delete from tape where ts<?", (t - 180,))
            alerts = radar.scan(frame, brain.s["trails"], unique, spot)
            if enabled and brain.adaptive:
                calls=desk.advance(brain.s,frame)
                import score
                score.update(brain.s,frame,calls)
                calls.extend([x for x in important(brain.s,frame,alerts) if x["kind"]!="MOVE" or not calls])
                brain.s["deskLog"]=(list(reversed(calls))+brain.s.get("deskLog",[]))[:40]
                alerts.extend(calls)
            ev = brain.step(frame) if enabled else []
            if enabled:
                state = brain.s
                if "lab" not in state:
                    state["lab"] = lab.initial()
                for result in lab.step(state["lab"], frame, ev):
                    c.execute("insert into experiments values(?,?)", (t, pack(result)))
            for e in ev:
                c.execute(
                    "insert into events values(?,?,?,?,?)",
                    (t, e["i"], e["action"], e["a"], pack(e)),
                )
            c.executemany(
                "insert into alerts values(?,?)", [(t, pack(r)) for r in alerts]
            )
            c.execute(
                "insert or replace into milker_state values(1,?)", (pack(brain.s),)
            )
        return ev, alerts

    def recent(self, table, n=80):
        assert table in ("events", "alerts")
        return [
            unpack(x[0])
            for x in self.c.execute(
                "select payload from " + table + " order by rowid desc limit ?", (n,)
            )
        ]
