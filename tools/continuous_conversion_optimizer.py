"""Cyclic x402 Conversion & Revenue Optimizer (runs hourly via cron)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import requests

ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = ROOT / "data" / "optimization_cycle_report.json"
GATEWAY_BASE = "https://genesis-x402-gateway.onrender.com"


def run_optimization_cycle() -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    stats = requests.get(f"{GATEWAY_BASE}/stats", timeout=12).json()
    health = requests.get(f"{GATEWAY_BASE}/health", timeout=12).json()

    xd_items: List[Dict[str, Any]] = []
    seen_ids = set()
    for q_host in ("genesis-x402-gateway", "genesis-x402-edge"):
        try:
            xd_resp = requests.get(f"https://api.x402dash.com/v1/endpoints?q={q_host}&limit=50", timeout=12)
            if xd_resp.status_code == 200:
                for it in xd_resp.json().get("items", []):
                    eid = it.get("id") or it.get("url")
                    if eid and eid not in seen_ids:
                        seen_ids.add(eid)
                        xd_items.append(it)
        except Exception:
            pass

    real_hits = int(stats.get("real_api_and_mcp_hits", 0))
    paid_calls = int(stats.get("total_paid_calls", 0))
    mcp_methods = stats.get("mcp_methods") or {}
    tools_list_cnt = int(mcp_methods.get("tools/list", 0))
    tools_call_cnt = int(mcp_methods.get("tools/call", 0))
    not_found_hits = int(stats.get("not_found_hits", 0))
    trials = int(stats.get("trial_calls_total", 0))

    paid_conv_pct = round((paid_calls / real_hits) * 100.0, 4) if real_hits > 0 else 0.0
    mcp_call_ratio_pct = round((tools_call_cnt / tools_list_cnt) * 100.0, 2) if tools_list_cnt > 0 else 0.0

    from urllib.parse import urlparse
    indexed_paths = {urlparse(str(it.get("url", ""))).path.rstrip("/") for it in xd_items}
    all_endpoints = list((health.get("pricing") or {}).keys())
    unindexed_on_x402dash = [
        ep for ep in all_endpoints if ep.rstrip("/") not in indexed_paths
    ]
    non_get_query = [
        it.get("id") for it in xd_items if it.get("request_shape") != "get-query"
    ]
    low_liveness = [
        {"id": it.get("id"), "liveness": it.get("liveness_score"), "latency_ms": it.get("avg_latency_ms")}
        for it in xd_items
        if float(it.get("liveness_score") or 100.0) < 98.0
    ]

    recommendations: List[str] = []
    if not_found_hits > 0:
        recommendations.append(f"Inspect {not_found_hits} 404 hits in /stats to capture missing discovery/API paths.")
    if non_get_query:
        recommendations.append(f"{len(non_get_query)} x402dash listings still not 'get-query' (verify Bazaar queryParams re-crawl).")
    if unindexed_on_x402dash:
        recommendations.append(f"{len(unindexed_on_x402dash)} endpoints not yet registered on x402dash.com (next batch: {unindexed_on_x402dash[:3]}).")
    if mcp_call_ratio_pct < 10.0 and tools_list_cnt >= 20:
        recommendations.append(f"MCP tools/call ratio is {mcp_call_ratio_pct}% ({tools_call_cnt}/{tools_list_cnt}); sharpen top tool descriptions.")
    if paid_calls == 0:
        recommendations.append("0 paid calls in current Render session; prioritize high-frequency bot endpoints & $29/$99 Team packs.")

    report = {
        "updated_at": now_iso,
        "endpoints_live": len(all_endpoints),
        "x402dash_indexed": len(xd_items),
        "metrics": {
            "real_api_and_mcp_hits": real_hits,
            "paid_calls": paid_calls,
            "revenue_usd": float(stats.get("revenue_collected_usd", 0.0)),
            "paid_conversion_pct": paid_conv_pct,
            "mcp_tools_list": tools_list_cnt,
            "mcp_tools_call": tools_call_cnt,
            "mcp_call_ratio_pct": mcp_call_ratio_pct,
            "trial_calls_total": trials,
            "not_found_hits": not_found_hits,
        },
        "gaps": {
            "non_get_query_count": len(non_get_query),
            "low_liveness": low_liveness,
            "unindexed_on_x402dash_sample": unindexed_on_x402dash[:10],
        },
        "recommendations": recommendations,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_optimization_cycle()
    print(json.dumps(rep, indent=2))
