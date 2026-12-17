"""Zero-KYC Prepaid Credit & Subscription Ledger (Base USDC / Nano XNO)."""

from __future__ import annotations

import os
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, Optional

DEFAULT_SAAS_DB = str(Path(__file__).resolve().parent.parent.parent / "data" / "genesis_saas.db")


class ZeroKycCreditLedger:
    """Manages prepaid Zero-KYC API keys funded via Base USDC or Nano XNO."""

    PLAN_PRICING_USD = {
        "token_guard_pro": 15.0,
        "webhook_relay_pro": 10.0,
        "pr_harness_pro": 19.0,
        "team_5k": 29.0,
        "pro_25k": 99.0,
        "x402_micro_100": 0.25,
    }

    PLAN_CREDITS = {
        "token_guard_pro": 50000,
        "webhook_relay_pro": 10000,
        "pr_harness_pro": 5000,
        "team_5k": 5000,
        "pro_25k": 25000,
        "x402_micro_100": 100,
    }

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.getenv("GENESIS_SAAS_DB_PATH", DEFAULT_SAAS_DB)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS saas_api_keys (
                    api_key TEXT PRIMARY KEY,
                    plan TEXT NOT NULL,
                    credits_remaining INTEGER NOT NULL,
                    created_at INTEGER NOT NULL,
                    tx_hash TEXT UNIQUE
                )
                """
            )
            conn.commit()

    def issue_key_for_payment(
        self,
        plan: str,
        tx_hash: str,
        credits: Optional[int] = None,
    ) -> Dict[str, Any]:
        norm_plan = plan if plan in self.PLAN_PRICING_USD else "token_guard_pro"
        resolved_credits = int(credits) if credits is not None else self.PLAN_CREDITS.get(norm_plan, 5000)
        norm_tx = tx_hash.strip().lower()
        with sqlite3.connect(self.db_path) as conn:
            existing = conn.execute(
                "SELECT api_key, plan, credits_remaining FROM saas_api_keys WHERE tx_hash = ?",
                (norm_tx,),
            ).fetchone()
            if existing:
                return {
                    "ok": True,
                    "api_key": existing[0],
                    "plan": existing[1],
                    "credits_remaining": existing[2],
                    "already_issued": True,
                }
            api_key = f"gns_live_{secrets.token_hex(16)}"
            conn.execute(
                "INSERT INTO saas_api_keys (api_key, plan, credits_remaining, created_at, tx_hash) VALUES (?, ?, ?, ?, ?)",
                (api_key, norm_plan, resolved_credits, int(time.time()), norm_tx),
            )
            conn.commit()
        return {
            "ok": True,
            "api_key": api_key,
            "plan": norm_plan,
            "credits_remaining": resolved_credits,
            "already_issued": False,
        }

    def consume_credit(self, api_key: str, cost_credits: int = 1) -> Dict[str, Any]:
        key = str(api_key or "").strip()
        if not key:
            return {"ok": False, "error": "Missing API key"}
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT plan, credits_remaining FROM saas_api_keys WHERE api_key = ?",
                (key,),
            ).fetchone()
            if not row:
                return {"ok": False, "error": "Invalid API key"}
            plan, rem = row[0], int(row[1])
            if rem < cost_credits:
                return {"ok": False, "error": "Insufficient credits", "plan": plan, "credits_remaining": rem}
            new_rem = rem - cost_credits
            conn.execute(
                "UPDATE saas_api_keys SET credits_remaining = ? WHERE api_key = ?",
                (new_rem, key),
            )
            conn.commit()
        return {"ok": True, "plan": plan, "credits_remaining": new_rem}
