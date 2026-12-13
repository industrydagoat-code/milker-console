"""KXBTC15M offline-first monitoring core. No orders or API credentials."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import json, sqlite3
from pathlib import Path

@dataclass(frozen=True)
class Quote:
    ticker: str
    side: str
    ask_cents: int
    bid_cents: int
    seconds_left: int
    observed_at: int

def round_boundary(epoch_seconds):
    return (epoch_seconds // 900 + 1) * 900

def rollback_blocked(prices, now, current_ask, threshold=15, window=90):
    """prices: (timestamp, ask_cents) for same ticker and side."""
    recent = [p for t,p in prices if now-window <= t <= now]
    return bool(recent and max(recent)-current_ask >= threshold)

def safety_decision(q, history, buys_this_round, sample_count, estimated_edge_cents=None):
    if q.side not in ("up","down") or not (1 <= q.ask_cents <= 99):
        return "INVALID"
    if q.seconds_left <= 0:
        return "CLOSED"
    if rollback_blocked(history, q.observed_at, q.ask_cents):
        return "BLOCK_ROLLBACK"
    if buys_this_round >= 4:
        return "BLOCK_BUY_LIMIT"
    if sample_count < 10:
        return "OBSERVE_INSUFFICIENT_EVIDENCE"
    if estimated_edge_cents is None or estimated_edge_cents <= 0:
        return "OBSERVE_NO_VERIFIED_EDGE"
    return "CANDIDATE_PAPER_ONLY"

def hold_position(bid_cents):
    return 90 <= bid_cents <= 99

class Ledger:
    def __init__(self, path):
        self.db=sqlite3.connect(str(path))
        self.db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, ts INTEGER NOT NULL, ticker TEXT NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS round_buys (ticker TEXT PRIMARY KEY, count INTEGER NOT NULL)")
        self.db.commit()
    def record(self, ts, ticker, kind, payload):
        with self.db:
            self.db.execute("INSERT INTO events(ts,ticker,kind,payload) VALUES(?,?,?,?)",(ts,ticker,kind,json.dumps(payload)))
    def count(self,ticker):
        row=self.db.execute("SELECT count FROM round_buys WHERE ticker=?",(ticker,)).fetchone()
        return row[0] if row else 0
    def reserve_paper_buy(self,ticker):
        with self.db:
            n=self.count(ticker)
            if n>=4: return False
            self.db.execute("INSERT INTO round_buys(ticker,count) VALUES(?,1) ON CONFLICT(ticker) DO UPDATE SET count=count+1",(ticker,))
            return True

def challenge_state(start_cents=1000, realized_cents=0, reserved_cents=0, committed_cents=0):
    available=start_cents+realized_cents-reserved_cents-committed_cents
    return {"start_cents":start_cents,"realized_cents":realized_cents,"reserved_cents":reserved_cents,"committed_cents":committed_cents,"available_cents":available}
