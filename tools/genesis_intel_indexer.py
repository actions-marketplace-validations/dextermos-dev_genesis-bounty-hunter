#!/usr/bin/env python3
"""Genesis Proprietary Threat-Intel & Cross-Venue Market-Intel Indexer.

Builds and maintains `data/genesis_intel_store.json` across runs so that
`/api/v1/intel/threat-feed` and `/api/v1/intel/arb-history` serve historical
rug-pull diffs, skill/package reputation history, and Polymarket+Kalshi
spread telemetry that cannot be fetched from any single free API.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

DEFAULT_STORE_PATH = ROOT_DIR / "data" / "genesis_intel_store.json"

SEED_NPM_PACKAGES = [
    "express",
    "axios",
    "viem",
    "ethers",
    "langchain",
    "@x402/fetch",
    "@x402/evm",
]

SEED_GITHUB_SKILLS = [
    "dextermos-dev/genesis-bounty-hunter",
]


def load_intel_store(store_path: Optional[Path] = None) -> Dict[str, Any]:
    path = store_path or DEFAULT_STORE_PATH
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("threat_intel", {"entries": {}, "flagged_blacklist": []})
                data.setdefault("market_intel", {"spread_snapshots": [], "recurring_spreads": {}})
                return data
        except Exception:
            pass
    return {
        "schema_version": 1,
        "updated_at": None,
        "threat_intel": {"entries": {}, "flagged_blacklist": []},
        "market_intel": {"spread_snapshots": [], "recurring_spreads": {}},
    }


def save_intel_store(store: Dict[str, Any], store_path: Optional[Path] = None) -> None:
    path = store_path or DEFAULT_STORE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    store["updated_at"] = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(store, indent=2, ensure_ascii=False), encoding="utf-8")


def record_threat_observation(
    store: Dict[str, Any],
    target_key: str,
    kind: str,
    verdict: str,
    risk_score: int,
    findings: List[Any],
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    ti = store.setdefault("threat_intel", {"entries": {}, "flagged_blacklist": []})
    entries: Dict[str, Any] = ti.setdefault("entries", {})

    fingerprint_payload = json.dumps(
        {"verdict": verdict, "risk_score": risk_score, "findings": findings, "extra": extra or {}},
        sort_keys=True,
    )
    content_hash = hashlib.sha256(fingerprint_payload.encode("utf-8")).hexdigest()[:16]

    prev = entries.get(target_key)
    rug_pull_diff = bool(prev and prev.get("rug_pull_diff"))
    if prev:
        prev_verdict = str(prev.get("verdict") or "")
        prev_score = int(prev.get("risk_score") or 0)
        if (
            (prev_verdict in ("ALLOW", "TRUSTED") and verdict in ("WARN", "RISKY", "BLOCK"))
            or (risk_score - prev_score >= 25)
        ):
            rug_pull_diff = True

    history: List[Dict[str, Any]] = list((prev or {}).get("history") or [])
    if not history or history[-1].get("content_hash") != content_hash:
        history.append(
            {
                "ts": now_iso,
                "verdict": verdict,
                "risk_score": risk_score,
                "content_hash": content_hash,
                "findings_count": len(findings),
            }
        )
    history = history[-10:]

    entry = {
        "target": target_key,
        "kind": kind,
        "first_seen": (prev or {}).get("first_seen") or now_iso,
        "last_seen": now_iso,
        "verdict": verdict,
        "risk_score": risk_score,
        "content_hash": content_hash,
        "rug_pull_diff": rug_pull_diff,
        "findings": findings[:10],
        "extra": extra or {},
        "history": history,
    }
    entries[target_key] = entry

    flagged = [
        {
            "target": k,
            "kind": v.get("kind"),
            "verdict": v.get("verdict"),
            "risk_score": v.get("risk_score"),
            "rug_pull_diff": bool(v.get("rug_pull_diff")),
            "last_seen": v.get("last_seen"),
        }
        for k, v in entries.items()
        if v.get("verdict") in ("BLOCK", "RISKY", "WARN")
    ]
    flagged.sort(key=lambda x: (int(x.get("risk_score") or 0), bool(x.get("rug_pull_diff"))), reverse=True)
    ti["flagged_blacklist"] = flagged[:100]
    return entry


def record_market_snapshot(store: Dict[str, Any], edge_data: Dict[str, Any]) -> int:
    now_iso = datetime.now(timezone.utc).isoformat()
    mi = store.setdefault("market_intel", {"spread_snapshots": [], "recurring_spreads": {}})
    snapshots: List[Dict[str, Any]] = mi.setdefault("spread_snapshots", [])
    recurring: Dict[str, Any] = mi.setdefault("recurring_spreads", {})

    added = 0
    for match in edge_data.get("cross_venue_matches") or []:
        pair_key = f"{match.get('polymarket_slug') or match.get('polymarket_question')}::{match.get('kalshi_ticker')}"
        spread_bps = float(match.get("yes_spread_bps") or 0.0)
        plan = match.get("action_plan") or {}
        net_bps = float(plan.get("net_arb_bps") or 0.0)
        snap = {
            "ts": now_iso,
            "pair_key": pair_key,
            "polymarket_question": match.get("polymarket_question"),
            "kalshi_ticker": match.get("kalshi_ticker"),
            "yes_spread_bps": spread_bps,
            "net_arb_bps": net_bps,
            "executable_arb": bool(plan.get("executable_arb")),
        }
        snapshots.append(snap)
        added += 1

        rec = recurring.get(pair_key) or {
            "pair_key": pair_key,
            "polymarket_question": match.get("polymarket_question"),
            "kalshi_ticker": match.get("kalshi_ticker"),
            "observations": 0,
            "max_spread_bps": 0.0,
            "avg_spread_bps": 0.0,
            "last_seen": now_iso,
            "last_action_plan": plan,
        }
        n = int(rec["observations"])
        rec["observations"] = n + 1
        rec["max_spread_bps"] = round(max(float(rec["max_spread_bps"]), spread_bps), 2)
        rec["avg_spread_bps"] = round(((float(rec["avg_spread_bps"]) * n) + spread_bps) / (n + 1), 2)
        rec["last_seen"] = now_iso
        rec["last_action_plan"] = plan
        recurring[pair_key] = rec

    for arb in edge_data.get("arb_candidates") or []:
        pair_key = f"polymarket::{arb.get('slug') or arb.get('question')}"
        net_bps = float(arb.get("arb_edge_bps") or 0.0)
        snap = {
            "ts": now_iso,
            "pair_key": pair_key,
            "polymarket_question": arb.get("question"),
            "kalshi_ticker": None,
            "yes_spread_bps": net_bps,
            "net_arb_bps": net_bps,
            "executable_arb": True,
        }
        snapshots.append(snap)
        added += 1

    mi["spread_snapshots"] = snapshots[-200:]
    return added


def run_indexer_cycle(store_path: Path = DEFAULT_STORE_PATH) -> Dict[str, Any]:
    from tools.live_x402_api_server import LiveX402MicroServiceServer

    server = LiveX402MicroServiceServer(verify_onchain=False)
    store = load_intel_store(store_path)

    audited_packages = 0
    for pkg in SEED_NPM_PACKAGES:
        try:
            res = server._audit_package_trust({"ecosystem": "npm", "name": pkg})
            if res.get("ok"):
                score = 80 if res.get("verdict") == "RISKY" else (45 if res.get("verdict") == "WARN" else 5)
                record_threat_observation(
                    store,
                    target_key=f"npm:{pkg}",
                    kind="npm_package",
                    verdict=str(res.get("verdict") or "TRUSTED"),
                    risk_score=score,
                    findings=list(res.get("osv_vuln_ids") or []),
                    extra={
                        "latest_version": res.get("latest_version"),
                        "has_install_scripts": res.get("has_install_scripts"),
                        "maintainers_count": res.get("maintainers_count"),
                    },
                )
                audited_packages += 1
        except Exception:
            continue

    audited_skills = 0
    for slug in SEED_GITHUB_SKILLS:
        try:
            res = server._audit_agent_skill(slug)
            if res.get("ok"):
                record_threat_observation(
                    store,
                    target_key=f"github:{slug}",
                    kind="github_skill",
                    verdict=str(res.get("verdict") or "ALLOW"),
                    risk_score=int(res.get("risk_score") or 0),
                    findings=list(res.get("findings") or []),
                    extra={"files_scanned": res.get("files_scanned") or []},
                )
                audited_skills += 1
        except Exception:
            continue

    market_snaps = 0
    try:
        edge = server._fetch_polymarket_edge(max_markets=12, min_liquidity=5000.0)
        if edge.get("ok"):
            market_snaps = record_market_snapshot(store, edge)
    except Exception:
        pass

    save_intel_store(store, store_path)
    return {
        "ok": True,
        "audited_packages": audited_packages,
        "audited_skills": audited_skills,
        "market_snapshots_added": market_snaps,
        "total_threat_entries": len(store["threat_intel"]["entries"]),
        "total_spread_snapshots": len(store["market_intel"]["spread_snapshots"]),
    }


if __name__ == "__main__":
    summary = run_indexer_cycle()
    print(json.dumps(summary, indent=2))
