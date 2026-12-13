"""Paper-only $10 challenge ledger. No external requests, account access, or orders.

A completed qualifying paper entry adds its execution cost (excluding fees) to
cumulative volume once. Unlocking $25 in promotional paper credit happens once
at $25 cumulative volume. The old bankroll is banked and the credit becomes the
new active bankroll. Profits/losses from the first stage are kept in that banked
balance. Pending positions must be settled before banking the prior balance.
"""

from __future__ import annotations
import sqlite3
from pathlib import Path

START_CENTS = 1000
VOLUME_TARGET_CENTS = 2500
CREDIT_CENTS = 2500


class ChallengeLedger:
    def __init__(self, db_path: str | Path):
        self.db = sqlite3.connect(str(db_path), isolation_level=None)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("""CREATE TABLE IF NOT EXISTS challenge_state (
            id INTEGER PRIMARY KEY CHECK(id=1), phase TEXT NOT NULL,
            active_cents INTEGER NOT NULL, reserved_cents INTEGER NOT NULL,
            committed_cents INTEGER NOT NULL, volume_cents INTEGER NOT NULL,
            credit_awarded_cents INTEGER NOT NULL, realized_pnl_cents INTEGER NOT NULL,
            bonus_pending INTEGER NOT NULL CHECK(bonus_pending IN (0,1)))""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS challenge_entries (
            execution_id TEXT PRIMARY KEY, cost_cents INTEGER NOT NULL,
            fee_cents INTEGER NOT NULL, phase TEXT NOT NULL,
            settled INTEGER NOT NULL DEFAULT 0)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS challenge_events (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, detail TEXT NOT NULL)""")
        self.db.execute("""INSERT OR IGNORE INTO challenge_state VALUES
            (1,'initial',1000,0,0,0,0,0,0)""")

    def state(self):
        r = self.db.execute(
            "SELECT phase,active_cents,reserved_cents,committed_cents,volume_cents,credit_awarded_cents,realized_pnl_cents,bonus_pending FROM challenge_state WHERE id=1"
        ).fetchone()
        return dict(
            zip(
                (
                    "phase",
                    "active_cents",
                    "reserved_cents",
                    "committed_cents",
                    "volume_cents",
                    "credit_awarded_cents",
                    "realized_pnl_cents",
                    "bonus_pending",
                ),
                r,
            )
        )

    def _award_if_ready(self):
        s = self.state()
        if (
            s["phase"] == "initial"
            and s["volume_cents"] >= VOLUME_TARGET_CENTS
            and s["committed_cents"] == 0
        ):
            self.db.execute(
                """UPDATE challenge_state SET phase='credit',
                reserved_cents=reserved_cents+active_cents,
                active_cents=?,credit_awarded_cents=?, bonus_pending=0 WHERE id=1""",
                (CREDIT_CENTS, CREDIT_CENTS),
            )
            self.db.execute(
                "INSERT INTO challenge_events(kind,detail) VALUES (?,?)",
                (
                    "BONUS_UNLOCK",
                    "Banked original remaining funds; $25 paper credit activated",
                ),
            )
            return True
        if s["phase"] == "initial" and s["volume_cents"] >= VOLUME_TARGET_CENTS:
            self.db.execute("UPDATE challenge_state SET bonus_pending=1 WHERE id=1")
        return False

    def entry(self, execution_id: str, cost_cents: int, fee_cents: int = 0):
        """Record a truly simulated fill once; count only entry not exit volume.

        Caller must perform pre-trade safety and executable-price checks.
        """
        if (
            not isinstance(execution_id, str)
            or not execution_id
            or type(cost_cents) != int
            or type(fee_cents) != int
            or cost_cents <= 0
            or fee_cents < 0
        ):
            raise ValueError("invalid paper execution")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self.db.execute(
                "SELECT 1 FROM challenge_entries WHERE execution_id=?", (execution_id,)
            ).fetchone():
                self.db.execute("COMMIT")
                return False
            s = self.state()
            if cost_cents + fee_cents > s["active_cents"]:
                raise ValueError("insufficient spendable paper balance")
            self.db.execute(
                "INSERT INTO challenge_entries(execution_id,cost_cents,fee_cents,phase) VALUES (?,?,?,?)",
                (execution_id, cost_cents, fee_cents, s["phase"]),
            )
            self.db.execute(
                """UPDATE challenge_state SET active_cents=active_cents-?,
                committed_cents=committed_cents+?, volume_cents=volume_cents+?,
                realized_pnl_cents=realized_pnl_cents-? WHERE id=1""",
                (
                    cost_cents + fee_cents,
                    cost_cents,
                    cost_cents if s["phase"] == "initial" else 0,
                    fee_cents,
                ),
            )
            self._award_if_ready()
            self.db.execute("COMMIT")
            return True
        except Exception:
            self.db.execute("ROLLBACK")
            raise

    def settle(self, execution_id: str, payout_cents: int):
        """Finalize an entry with actual simulated settlement/exit proceeds.

        Payout is net of any exit fees; costs and entry fees were charged on entry.
        """
        if type(payout_cents) != int or payout_cents < 0:
            raise ValueError("negative payout")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            r = self.db.execute(
                "SELECT cost_cents,settled FROM challenge_entries WHERE execution_id=?",
                (execution_id,),
            ).fetchone()
            if r is None:
                raise ValueError("unknown execution")
            if r[1]:
                self.db.execute("COMMIT")
                return False
            self.db.execute(
                "UPDATE challenge_entries SET settled=1 WHERE execution_id=?",
                (execution_id,),
            )
            self.db.execute(
                """UPDATE challenge_state SET active_cents=active_cents+?,
                committed_cents=committed_cents-?, realized_pnl_cents=realized_pnl_cents+? WHERE id=1""",
                (payout_cents, r[0], payout_cents - r[0]),
            )
            self._award_if_ready()
            self.db.execute("COMMIT")
            return True
        except Exception:
            self.db.execute("ROLLBACK")
            raise

    def close(self):
        self.db.close()
