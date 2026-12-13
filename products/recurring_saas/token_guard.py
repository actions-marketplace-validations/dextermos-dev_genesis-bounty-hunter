"""Product #1: LLM Agent Loop Circuit-Breaker, Token Compressor & Injection Firewall."""

from __future__ import annotations

import hashlib
import html
import json
import re
import time
from typing import Any, Dict, List, Tuple


class TokenGuardProxy:
    """Protects coding/AI agents from runaway token burn, infinite loops, and prompt injections."""

    EST_USD_PER_1K_TOKENS = 0.003

    def __init__(self):
        # session_id -> {"calls": int, "est_spend_usd": float, "tokens_saved": int, "recent_hashes": List[str]}
        self._sessions: Dict[str, Dict[str, Any]] = {}

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        return max(1, (len(text) + 3) // 4) if text else 0

    @staticmethod
    def _compress_payload(raw_text: str) -> str:
        s = raw_text.strip()
        if not s:
            return ""
        # Strip <script>/<style> and HTML tags if HTML-like
        if "<" in s and ">" in s and ("<html" in s.lower() or "<div" in s.lower() or "<body" in s.lower() or "<script" in s.lower()):
            s = re.sub(r"<(script|style|svg|noscript)[^>]*>.*?</\1>", " ", s, flags=re.IGNORECASE | re.DOTALL)
            s = re.sub(r"<[^>]+>", " ", s)
            s = html.unescape(s)
        # Compact JSON by removing null/empty fields
        if s.startswith("{") or s.startswith("["):
            try:
                parsed = json.loads(s)

                def _prune(obj: Any) -> Any:
                    if isinstance(obj, dict):
                        return {k: _prune(v) for k, v in obj.items() if v not in (None, "", [], {})}
                    if isinstance(obj, list):
                        return [_prune(x) for x in obj if x not in (None, "", [], {})]
                    return obj

                return json.dumps(_prune(parsed), separators=(",", ":"), ensure_ascii=False)
            except Exception:
                pass
        # Collapse excessive whitespace/blank lines
        s = re.sub(r"[ \t]+", " ", s)
        s = re.sub(r"\n{3,}", "\n\n", s)
        return s.strip()

    @staticmethod
    def _scan_injection(text: str) -> Tuple[bool, List[str]]:
        patterns = [
            ("override_instructions", r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions"),
            ("secret_exfil", r"(reveal|print|send|exfiltrate)\s+.*(private\s*key|\.env|api\s*key|ssh)"),
            ("system_prompt_leak", r"(system\s+prompt|developer\s+message)\s+(verbatim|leak|output)"),
            ("remote_shell_pipe", r"(curl|wget)\s+[^\n|]{1,160}\|\s*(sh|bash|zsh)"),
        ]
        signals = [name for name, pat in patterns if re.search(pat, text, re.IGNORECASE)]
        return (len(signals) == 0), signals

    def process(
        self,
        content: str,
        session_id: str = "default",
        max_budget_usd: float = 5.0,
        max_loop_repeats: int = 3,
        max_output_chars: int = 12000,
    ) -> Dict[str, Any]:
        raw = str(content or "")
        sid = str(session_id or "default").strip() or "default"
        sess = self._sessions.setdefault(
            sid,
            {"calls": 0, "est_spend_usd": 0.0, "tokens_saved": 0, "recent_hashes": [], "updated_at": time.time()},
        )

        content_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
        sess["calls"] += 1
        sess["recent_hashes"].append(content_hash)
        sess["recent_hashes"] = sess["recent_hashes"][-20:]
        sess["updated_at"] = time.time()

        repeat_count = sum(1 for h in sess["recent_hashes"][-max(2, int(max_loop_repeats)) :] if h == content_hash)
        loop_detected = repeat_count >= max(2, int(max_loop_repeats))

        tokens_before = self._estimate_tokens(raw)
        compressed = self._compress_payload(raw)[: max(200, int(max_output_chars))]
        tokens_after = self._estimate_tokens(compressed)
        tokens_saved = max(0, tokens_before - tokens_after)
        sess["tokens_saved"] += tokens_saved

        call_cost_usd = round((tokens_after / 1000.0) * self.EST_USD_PER_1K_TOKENS, 6)
        sess["est_spend_usd"] = round(sess["est_spend_usd"] + call_cost_usd, 6)
        budget_exceeded = sess["est_spend_usd"] > float(max_budget_usd)

        safe_content, signals = self._scan_injection(compressed)
        circuit_open = loop_detected or budget_exceeded or not safe_content
        reason = (
            "infinite_loop_detected"
            if loop_detected
            else ("session_budget_exceeded" if budget_exceeded else ("prompt_injection_blocked" if not safe_content else None))
        )

        savings_pct = round((tokens_saved / tokens_before) * 100.0, 1) if tokens_before > 0 else 0.0
        return {
            "ok": not circuit_open,
            "action": "HALT_LOOP" if circuit_open else "ALLOW",
            "halt_reason": reason,
            "session_id": sid,
            "session_calls": sess["calls"],
            "session_est_spend_usd": sess["est_spend_usd"],
            "session_tokens_saved_total": sess["tokens_saved"],
            "tokens_before": tokens_before,
            "tokens_after": tokens_after,
            "tokens_saved": tokens_saved,
            "savings_pct": savings_pct,
            "injection_signals": signals,
            "compressed_content": "" if circuit_open else compressed,
        }
