"""Product #2: Reliable Webhook Delivery & Dead-Letter Replay Proxy."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

DEFAULT_SAAS_DB = str(Path(__file__).resolve().parent.parent.parent / "data" / "genesis_saas.db")


class WebhookRelayProxy:
    """Receives webhooks, signs with HMAC-SHA256, delivers, and stores failures in a replayable DLQ."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.getenv("GENESIS_SAAS_DB_PATH", DEFAULT_SAAS_DB)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS webhook_endpoints (
                    endpoint_id TEXT PRIMARY KEY,
                    target_url TEXT NOT NULL,
                    signing_secret TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS webhook_deliveries (
                    delivery_id TEXT PRIMARY KEY,
                    endpoint_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempts INTEGER NOT NULL,
                    last_status_code INTEGER,
                    last_error TEXT,
                    next_retry_at INTEGER,
                    created_at INTEGER NOT NULL
                )
                """
            )
            conn.commit()

    def register_endpoint(self, target_url: str, signing_secret: Optional[str] = None) -> Dict[str, Any]:
        url = str(target_url or "").strip()
        if not (url.startswith("https://") or url.startswith("http://")):
            return {"ok": False, "error": "target_url must start with http:// or https://"}
        eid = f"wh_{secrets.token_hex(8)}"
        secret = str(signing_secret or f"whsec_{secrets.token_hex(16)}")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO webhook_endpoints (endpoint_id, target_url, signing_secret, created_at) VALUES (?, ?, ?, ?)",
                (eid, url, secret, int(time.time())),
            )
            conn.commit()
        return {
            "ok": True,
            "endpoint_id": eid,
            "target_url": url,
            "signing_secret": secret,
            "ingest_path": f"/api/v1/webhooks/ingest/{eid}",
        }

    @staticmethod
    def _sign_payload(secret: str, body_bytes: bytes) -> str:
        return "sha256=" + hmac.new(secret.encode("utf-8"), body_bytes, hashlib.sha256).hexdigest()

    def _attempt_delivery(self, target_url: str, secret: str, payload_str: str) -> tuple[bool, int, str]:
        sig = self._sign_payload(secret, payload_str.encode("utf-8"))
        try:
            resp = requests.post(
                target_url,
                data=payload_str,
                headers={"Content-Type": "application/json", "X-Genesis-Signature": sig},
                timeout=8,
            )
            code = int(getattr(resp, "status_code", 0))
            if 200 <= code < 300:
                return True, code, ""
            return False, code, f"HTTP {code}"
        except Exception as exc:
            return False, 0, str(exc)

    def ingest_and_deliver(self, endpoint_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT target_url, signing_secret FROM webhook_endpoints WHERE endpoint_id = ?",
                (endpoint_id,),
            ).fetchone()
            if not row:
                return {"ok": False, "error": "Unknown webhook endpoint_id"}
            target_url, secret = row[0], row[1]

        delivery_id = f"dlv_{secrets.token_hex(8)}"
        payload_str = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        delivered, code, err = self._attempt_delivery(target_url, secret, payload_str)
        status = "DELIVERED" if delivered else "DLQ_PENDING_RETRY"
        next_retry = None if delivered else int(time.time()) + 60

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO webhook_deliveries
                (delivery_id, endpoint_id, payload_json, status, attempts, last_status_code, last_error, next_retry_at, created_at)
                VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?)
                """,
                (delivery_id, endpoint_id, payload_str, status, code, err, next_retry, int(time.time())),
            )
            conn.commit()
        return {
            "ok": delivered,
            "delivery_id": delivery_id,
            "endpoint_id": endpoint_id,
            "status": status,
            "http_status": code,
            "error": err or None,
            "next_retry_at": next_retry,
        }

    def list_dlq(self, endpoint_id: str) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT delivery_id, attempts, last_status_code, last_error, next_retry_at, created_at
                FROM webhook_deliveries
                WHERE endpoint_id = ? AND status != 'DELIVERED'
                ORDER BY created_at DESC LIMIT 50
                """,
                (endpoint_id,),
            ).fetchall()
        items: List[Dict[str, Any]] = [
            {
                "delivery_id": r[0],
                "attempts": r[1],
                "last_status_code": r[2],
                "last_error": r[3],
                "next_retry_at": r[4],
                "created_at": r[5],
            }
            for r in rows
        ]
        return {"ok": True, "endpoint_id": endpoint_id, "dlq_count": len(items), "items": items}

    def replay_delivery(self, delivery_id: str) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT d.endpoint_id, d.payload_json, d.attempts, e.target_url, e.signing_secret
                FROM webhook_deliveries d
                JOIN webhook_endpoints e ON d.endpoint_id = e.endpoint_id
                WHERE d.delivery_id = ?
                """,
                (delivery_id,),
            ).fetchone()
            if not row:
                return {"ok": False, "error": "delivery_id not found"}
            eid, payload_str, attempts, target_url, secret = row
            attempts = int(attempts) + 1
            delivered, code, err = self._attempt_delivery(target_url, secret, payload_str)
            status = "DELIVERED" if delivered else "DLQ_PENDING_RETRY"
            backoff = min(72 * 3600, 60 * (2 ** min(10, attempts)))
            next_retry = None if delivered else int(time.time()) + backoff
            conn.execute(
                """
                UPDATE webhook_deliveries
                SET status = ?, attempts = ?, last_status_code = ?, last_error = ?, next_retry_at = ?
                WHERE delivery_id = ?
                """,
                (status, attempts, code, err, next_retry, delivery_id),
            )
            conn.commit()
        return {
            "ok": delivered,
            "delivery_id": delivery_id,
            "endpoint_id": eid,
            "status": status,
            "attempts": attempts,
            "http_status": code,
            "error": err or None,
        }
