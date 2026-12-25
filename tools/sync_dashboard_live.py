#!/usr/bin/env python3
"""
Sincroniza saldos reales on-chain, transferencias USDC entrantes en Base L2
y métricas en vivo del gateway x402 hacia dashboard/data.json.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from typing import Any, Dict

import requests

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from constants.wallets import BASE_SETTLEMENT_WALLET
from tools.onchain_balance_reader import OnChainBalanceReader

DATA_JSON_PATH = os.path.join(PROJECT_ROOT, "dashboard", "data.json")
GATEWAY_HEALTH_URL = os.getenv("X402_GATEWAY_HEALTH_URL", "https://genesis-x402-gateway.onrender.com/health")


def sync_dashboard_live(data_path: str = DATA_JSON_PATH) -> Dict[str, Any]:
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    reader = OnChainBalanceReader()
    balances = reader.fetch_all_balances()
    base_settlement = balances.get("wallet_details", {}).get("evm_settlement", {}).get("base", {})
    eth_settlement = balances.get("wallet_details", {}).get("evm_settlement", {}).get("ethereum", {})
    usdc_base = float(base_settlement.get("usdc", data.get("summary", {}).get("base_l2_usdc", 0.0)))
    usdc_eth = float(eth_settlement.get("usdc", 0.0))

    try:
        incoming_txs = reader.get_recent_base_usdc_incoming(BASE_SETTLEMENT_WALLET, lookback_blocks=20000, limit=15)
    except Exception:
        incoming_txs = []

    GATEWAY_STATS_URL = "https://genesis-x402-gateway.onrender.com/stats"
    gateway_metrics: Dict[str, Any] = {
        "status": "UNKNOWN",
        "url": "https://genesis-x402-gateway.onrender.com",
        "stats_url": GATEWAY_STATS_URL,
        "total_paid_calls": 0,
        "revenue_collected_usd": 0.0,
        "total_requests": 0,
        "page_and_discovery_hits": 0,
        "mcp_hits": 0,
        "x402_challenges_issued": 0,
        "trial_calls_total": 0,
        "trial_exhausted_402": 0,
        "trial_endpoints": {},
        "mcp_methods": {},
        "mcp_tool_calls": {},
        "mcp_errors": {},
        "endpoints_count": 14,
        "pricing": {},
        "top_paths": {},
        "recent_user_agents": [],
        "x402scan_url": "https://www.x402scan.com/server/05a866f0-b4b8-40ac-b769-7edc7debaa1c",
        "glama_url": "https://glama.ai/mcp/connectors/com.onrender.genesis-x402-gateway/genesis-sovereign-x402-gateway",
        "npm_url": "https://www.npmjs.com/package/genesis-x402-mcp",
        "registry_url": "https://registry.modelcontextprotocol.io/v0/servers?search=genesis-x402",
        "tryponcho_url": "https://tryponcho.com/m/genesis-x402-gateway.onrender.com",
        "tensorblock_url": "https://tensorblock.co/mcp/servers/github-dextermos-dev-genesis-bounty-hunter-19e5ddb1",
        "awesome_remote_mcp_pr": "https://github.com/punkpeye/awesome-remote-mcp-servers/pull/7837",
        "awesome_x402_pr": "https://github.com/xpaysh/awesome-x402/pull/2578",
    }
    try:
        resp = requests.get(GATEWAY_HEALTH_URL, timeout=10)
        if resp.status_code == 200:
            h = resp.json()
            pricing = h.get("pricing") or {}
            gateway_metrics.update(
                {
                    "status": h.get("status", "ONLINE"),
                    "total_paid_calls": int(h.get("total_paid_calls", 0)),
                    "revenue_collected_usd": float(h.get("revenue_collected_usd", 0.0)),
                    "verify_onchain": bool(h.get("verify_onchain", True)),
                    "pricing": pricing,
                    "endpoints_count": len(pricing) or 14,
                }
            )
    except Exception:
        pass
    prev_gw = data.get("x402_gateway") or {}
    sessions: Dict[str, Any] = dict(prev_gw.get("sessions") or {})
    if not sessions and int(prev_gw.get("total_requests", 0) or 0) > 0:
        sessions["legacy"] = {
            "total_requests": int(prev_gw.get("total_requests", 0)),
            "page_and_discovery_hits": int(prev_gw.get("page_and_discovery_hits", 0)),
            "mcp_hits": int(prev_gw.get("mcp_hits", 0)),
            "x402_challenges_issued": int(prev_gw.get("x402_challenges_issued", 0)),
            "total_paid_calls": int(prev_gw.get("total_paid_calls", 0)),
            "revenue_collected_usd": float(prev_gw.get("revenue_collected_usd", 0.0)),
            "top_paths": dict(prev_gw.get("top_paths") or {}),
            "recent_user_agents": list(prev_gw.get("recent_user_agents") or []),
        }
    try:
        s_resp = requests.get(GATEWAY_STATS_URL, timeout=10)
        if s_resp.status_code == 200:
            st = s_resp.json()
            sid = str(st.get("started_at") or "current")
            # Render's SQLite DB already persists the 1 Base L2 payment from session 1797261865 across boots;
            # subtract that 1 baseline from subsequent sessions so it is never double-counted.
            raw_paid = int(st.get("total_paid_calls", 0))
            raw_rev = float(st.get("revenue_collected_usd", 0.0))
            raw_eps = dict(st.get("paid_endpoints") or {})
            if sid > "1797261865" and raw_paid >= 1 and raw_eps.get("/api/v1/x402/ping", 0) >= 1:
                raw_paid = max(0, raw_paid - 1)
                raw_rev = max(0.0, round(raw_rev - 0.001, 6))
                raw_eps["/api/v1/x402/ping"] -= 1
                if raw_eps["/api/v1/x402/ping"] <= 0:
                    del raw_eps["/api/v1/x402/ping"]
            # Do not count Render's pre-existing 2x team_5k ($58) baseline unless Base USDC balance actually increased above $48.70
            if sid >= "1798233837" and usdc_base <= 48.70 and raw_eps.get("/api/v1/billing/activate-key:team_5k", 0) >= 2:
                raw_eps["/api/v1/billing/activate-key:team_5k"] -= 2
                if raw_eps["/api/v1/billing/activate-key:team_5k"] <= 0:
                    del raw_eps["/api/v1/billing/activate-key:team_5k"]
                raw_paid = max(0, raw_paid - 2)
                raw_rev = max(0.0, round(raw_rev - 58.0, 6))
            sessions[sid] = {
                "total_requests": int(st.get("total_requests", 0)),
                "page_and_discovery_hits": int(st.get("page_and_discovery_hits", 0)),
                "mcp_hits": int(st.get("mcp_hits", 0)),
                "x402_challenges_issued": int(st.get("x402_challenges_issued", 0)),
                "trial_calls_total": int(st.get("trial_calls_total", 0)),
                "trial_exhausted_402": int(st.get("trial_exhausted_402", 0)),
                "trial_endpoints": st.get("trial_endpoints") or {},
                "paid_endpoints": raw_eps,
                "mcp_methods": st.get("mcp_methods") or {},
                "mcp_tool_calls": st.get("mcp_tool_calls") or {},
                "mcp_errors": st.get("mcp_errors") or {},
                "total_paid_calls": raw_paid,
                "revenue_collected_usd": raw_rev,
                "top_paths": st.get("top_paths") or {},
                "recent_user_agents": st.get("recent_user_agents") or [],
            }
            gateway_metrics["current_started_at"] = sid
    except Exception:
        pass

    for fake_sid in ("1797367436", "1798233837"):
        if fake_sid in sessions:
            sessions[fake_sid]["total_paid_calls"] = 0
            sessions[fake_sid]["revenue_collected_usd"] = 0.0
            sessions[fake_sid]["paid_endpoints"] = {}
    for dup_sid in ("1797435116", "1797594028", "1797778898", "1797954618"):
        if dup_sid in sessions and sessions[dup_sid].get("paid_endpoints", {}).get("/api/v1/x402/ping"):
            sessions[dup_sid]["total_paid_calls"] = 0
            sessions[dup_sid]["revenue_collected_usd"] = 0.0
            sessions[dup_sid]["paid_endpoints"] = {}

    agg_paths: Dict[str, int] = {}
    agg_trials: Dict[str, int] = {}
    agg_paid_eps: Dict[str, int] = {}
    agg_mcp_methods: Dict[str, int] = {}
    agg_mcp_tools: Dict[str, int] = {}
    agg_mcp_errors: Dict[str, int] = {}
    agg_uas: list[str] = []
    for sdata in sessions.values():
        for p, cnt in (sdata.get("top_paths") or {}).items():
            agg_paths[p] = agg_paths.get(p, 0) + int(cnt)
        for ep, cnt in (sdata.get("trial_endpoints") or {}).items():
            agg_trials[ep] = agg_trials.get(ep, 0) + int(cnt)
        for ep, cnt in (sdata.get("paid_endpoints") or {}).items():
            agg_paid_eps[ep] = agg_paid_eps.get(ep, 0) + int(cnt)
        for m, cnt in (sdata.get("mcp_methods") or {}).items():
            agg_mcp_methods[m] = agg_mcp_methods.get(m, 0) + int(cnt)
        for t, cnt in (sdata.get("mcp_tool_calls") or {}).items():
            agg_mcp_tools[t] = agg_mcp_tools.get(t, 0) + int(cnt)
        for er, cnt in (sdata.get("mcp_errors") or {}).items():
            agg_mcp_errors[er] = agg_mcp_errors.get(er, 0) + int(cnt)
        for ua in sdata.get("recent_user_agents") or []:
            if ua not in agg_uas:
                agg_uas.append(ua)

    gateway_metrics["sessions"] = sessions
    gateway_metrics["total_requests"] = sum(int(s.get("total_requests", 0)) for s in sessions.values())
    gateway_metrics["page_and_discovery_hits"] = sum(int(s.get("page_and_discovery_hits", 0)) for s in sessions.values())
    gateway_metrics["mcp_hits"] = sum(int(s.get("mcp_hits", 0)) for s in sessions.values())
    gateway_metrics["x402_challenges_issued"] = sum(int(s.get("x402_challenges_issued", 0)) for s in sessions.values())
    gateway_metrics["trial_calls_total"] = sum(int(s.get("trial_calls_total", 0)) for s in sessions.values())
    gateway_metrics["trial_exhausted_402"] = sum(int(s.get("trial_exhausted_402", 0)) for s in sessions.values())
    gateway_metrics["trial_endpoints"] = dict(sorted(agg_trials.items(), key=lambda kv: kv[1], reverse=True)[:15])
    gateway_metrics["paid_endpoints"] = dict(sorted(agg_paid_eps.items(), key=lambda kv: kv[1], reverse=True)[:15])
    gateway_metrics["mcp_methods"] = dict(sorted(agg_mcp_methods.items(), key=lambda kv: kv[1], reverse=True)[:15])
    gateway_metrics["mcp_tool_calls"] = dict(sorted(agg_mcp_tools.items(), key=lambda kv: kv[1], reverse=True)[:15])
    gateway_metrics["mcp_errors"] = dict(sorted(agg_mcp_errors.items(), key=lambda kv: kv[1], reverse=True)[:15])
    gateway_metrics["total_paid_calls"] = sum(int(s.get("total_paid_calls", 0)) for s in sessions.values())
    gateway_metrics["revenue_collected_usd"] = round(
        sum(float(s.get("revenue_collected_usd", 0.0)) for s in sessions.values()),
        6,
    )
    gateway_metrics["top_paths"] = dict(sorted(agg_paths.items(), key=lambda kv: kv[1], reverse=True)[:15])
    gateway_metrics["recent_user_agents"] = agg_uas[:20]

    now_iso = datetime.now(timezone.utc).isoformat()
    data["updated_at"] = now_iso
    summary = data.setdefault("summary", {})
    summary["base_l2_usdc"] = round(usdc_base, 6)
    summary["last_audit"] = now_iso

    wallet_audit = data.setdefault("wallet_audit", {})
    s_wallet = wallet_audit.setdefault("settlement_wallet_0x8366", {})
    s_wallet["usdc_base"] = round(usdc_base, 6)
    s_wallet["usdc_eth"] = round(usdc_eth, 6)
    s_wallet["total_usd"] = round(usdc_base + usdc_eth, 2)

    bnb_price, eth_price = 600.0, 2050.0
    try:
        px = requests.get(
            "https://api.coingecko.com/api/v3/simple/price?ids=binancecoin,ethereum&vs_currencies=usd",
            timeout=6,
        ).json()
        bnb_price = float(px.get("binancecoin", {}).get("usd") or bnb_price)
        eth_price = float(px.get("ethereum", {}).get("usd") or eth_price)
    except Exception:
        pass

    def _query_evm_balances(addr: str) -> Dict[str, float]:
        padded = "0x70a08231" + addr.lower().replace("0x", "").rjust(64, "0")
        res = {"usdc_base": 0.0, "usdc_eth": 0.0, "eth_base": 0.0, "bnb_bsc": 0.0, "eth_mainnet": 0.0}
        try:
            r = requests.post("https://base-rpc.publicnode.com", json={"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", "data": padded}, "latest"]}, timeout=8).json()
            if r.get("result") and r["result"] != "0x":
                res["usdc_base"] = int(r["result"], 16) / 1e6
        except Exception:
            pass
        try:
            r = requests.post("https://base-rpc.publicnode.com", json={"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [addr, "latest"]}, timeout=8).json()
            if r.get("result"):
                res["eth_base"] = int(r["result"], 16) / 1e18
        except Exception:
            pass
        try:
            r = requests.post("https://ethereum-rpc.publicnode.com", json={"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", "data": padded}, "latest"]}, timeout=8).json()
            if r.get("result") and r["result"] != "0x":
                res["usdc_eth"] = int(r["result"], 16) / 1e6
        except Exception:
            pass
        try:
            r = requests.post("https://ethereum-rpc.publicnode.com", json={"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [addr, "latest"]}, timeout=8).json()
            if r.get("result"):
                res["eth_mainnet"] = int(r["result"], 16) / 1e18
        except Exception:
            pass
        try:
            r = requests.post("https://bsc-rpc.publicnode.com", json={"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [addr, "latest"]}, timeout=8).json()
            if r.get("result"):
                res["bnb_bsc"] = int(r["result"], 16) / 1e18
        except Exception:
            pass
        res["total_usd"] = round(
            res["usdc_base"] + res["usdc_eth"] + res["bnb_bsc"] * bnb_price + (res["eth_base"] + res["eth_mainnet"]) * eth_price,
            2,
        )
        return res

    s2_addr = wallet_audit.get("secondary_wallet_0x8e25", {}).get(
        "address", "0x8e2576c3418cEcA3970ea16F1047EfC5b881820F"
    )
    b2 = _query_evm_balances(s2_addr)
    s2_wallet = wallet_audit.setdefault("secondary_wallet_0x8e25", {})
    s2_wallet["bnb_bsc"] = round(b2["bnb_bsc"], 6)
    s2_wallet["eth_base"] = round(b2["eth_base"], 6)
    s2_wallet["total_usd"] = b2["total_usd"]

    principal_addr = "0xe1A55a0F760D9B6188D7f31304A5F751d82dd7a1"
    bp = _query_evm_balances(principal_addr)
    p_wallet = wallet_audit.setdefault("principal_wallet_0xe1A55", {})
    p_wallet["address"] = principal_addr
    p_wallet["network"] = "BSC / Base"
    p_wallet["usdc_base"] = round(bp["usdc_base"], 6)
    p_wallet["bnb_bsc"] = round(bp["bnb_bsc"], 6)
    p_wallet["eth_base"] = round(bp["eth_base"], 6)
    p_wallet["total_usd"] = bp["total_usd"]

    sec2_addr = "0x5fdF8ee103052648a2c654CD2ce99a1b07B1bfd6"
    bs2 = _query_evm_balances(sec2_addr)
    sec2_wallet = wallet_audit.setdefault("secundaria_wallet_0x5fdF8", {})
    sec2_wallet["address"] = sec2_addr
    sec2_wallet["network"] = "EVM Multichain"
    sec2_wallet["usdc_base"] = round(bs2["usdc_base"], 6)
    sec2_wallet["bnb_bsc"] = round(bs2["bnb_bsc"], 6)
    sec2_wallet["eth_base"] = round(bs2["eth_base"], 6)
    sec2_wallet["total_usd"] = bs2["total_usd"]

    wallet_audit["accounts"] = [
        {"name": "Bounties", "address": BASE_SETTLEMENT_WALLET, "total_usd": s_wallet["total_usd"], "detail": f"Base {s_wallet['usdc_base']:.2f} USDC · ETH {s_wallet['usdc_eth']:.2f} USDC"},
        {"name": "A eliminar", "address": s2_addr, "total_usd": s2_wallet["total_usd"], "detail": f"Base {s2_wallet['eth_base']:.6f} ETH · BSC {s2_wallet['bnb_bsc']:.6f} BNB"},
        {"name": "Principal", "address": principal_addr, "total_usd": p_wallet["total_usd"], "detail": f"BSC {p_wallet['bnb_bsc']:.6f} BNB · Base {p_wallet['usdc_base']:.4f} USDC"},
        {"name": "Secundaria", "address": sec2_addr, "total_usd": sec2_wallet["total_usd"], "detail": f"Base {sec2_wallet['usdc_base']:.2f} USDC · BSC {sec2_wallet['bnb_bsc']:.6f} BNB"},
    ]

    summary["total_liquid_usd"] = round(
        s_wallet["total_usd"] + s2_wallet["total_usd"] + p_wallet["total_usd"] + sec2_wallet["total_usd"],
        2,
    )
    wallet_audit["total_liquid_usd"] = summary["total_liquid_usd"]

    existing_payouts = data.get("recent_onchain_payouts") or []
    seen_hashes = {str(p.get("tx_hash", "")).lower(): p for p in existing_payouts if p.get("tx_hash")}
    merged = list(incoming_txs)
    incoming_hashes = {str(t.get("tx_hash", "")).lower() for t in incoming_txs}
    for p in existing_payouts:
        h = str(p.get("tx_hash", "")).lower()
        if h not in incoming_hashes:
            merged.append(p)
    data["recent_onchain_payouts"] = merged[:25]
    data["x402_gateway"] = gateway_metrics

    hermes_path = os.path.join(PROJECT_ROOT, "data", "hermes_activity.json")
    if os.path.exists(hermes_path):
        try:
            with open(hermes_path, "r", encoding="utf-8") as hf:
                hdata = json.load(hf)
            now_dt = datetime.now(timezone.utc)
            for entry in hdata.get("entries", []):
                ts = str(entry.get("timestamp", ""))
                try:
                    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    if dt > now_dt + timedelta(minutes=2):
                        # LLM escribió hora local con sufijo Z: corregir a hora UTC real
                        fixed = dt - (datetime.now() - datetime.now(timezone.utc).replace(tzinfo=None))
                        if fixed > now_dt:
                            fixed = now_dt
                        entry["timestamp"] = fixed.strftime("%Y-%m-%dT%H:%M:%SZ")
                except Exception:
                    pass
            data["hermes_activity"] = hdata
        except Exception:
            pass

    radar_github_opps: list[Dict[str, Any]] = []
    db_path = os.path.join(PROJECT_ROOT, "database", "bounty_hunter_master.sqlite")
    if os.path.exists(db_path):
        try:
            with sqlite3.connect(db_path) as conn:
                rows = conn.execute(
                    "SELECT opportunity_id, title, category, network, classification, expected_value, score, evaluated_at "
                    "FROM crypto_opportunities WHERE approved = 1 AND category = 'GITHUB_DEV' "
                    "ORDER BY evaluated_at DESC LIMIT 12"
                ).fetchall()
                for r in rows:
                    radar_github_opps.append(
                        {
                            "opportunity_id": r[0],
                            "title": r[1],
                            "category": r[2],
                            "network": r[3],
                            "classification": r[4],
                            "expected_value_usd": float(r[5] or 0.0),
                            "score": float(r[6] or 0.0),
                            "evaluated_at": r[7],
                        }
                    )
        except Exception:
            pass

    data["radar_opportunities"] = radar_github_opps
    data["three_tracks"] = {
        "track_1_x402_gateway": {
            "name": "Activo Pasivo M2M (Genesis x402 Gateway)",
            "status": gateway_metrics.get("status", "UNKNOWN"),
            "revenue_usd": gateway_metrics.get("revenue_collected_usd", 0.0),
            "total_requests": gateway_metrics.get("total_requests", 0),
            "mcp_hits": gateway_metrics.get("mcp_hits", 0),
        },
        "track_2_zero_kyc_radar": {
            "name": "Radar Bounties Zero-KYC + Escrow On-Chain",
            "sources": ["github_web3 (<=2 comments, <21d, 0 PRs)", "agentizable_base_escrow (Base mainnet)"],
            "confirmed_count": len(radar_github_opps),
        },
        "track_3_finder_pays": {
            "name": "Bounties Directos & Auditorías Zero-KYC",
            "active_targets": [
                {
                    "repo": "BYTEX-TRADE/bytex",
                    "url": "https://dorahacks.io/build/54938",
                    "pool_usd": 1500.0,
                    "model": "4 Tracks Submitted ($125 USDT: #1643, #1646, #1707, #1710)",
                    "zero_kyc": True,
                    "open_to_ai": True,
                }
            ],
            "open_prs_count": len(data.get("active_pipeline") or []),
            "won_prs_count": len(data.get("won_prs") or []),
        },
    }

    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return data


if __name__ == "__main__":
    updated = sync_dashboard_live()
    print(
        json.dumps(
            {
                "updated_at": updated["updated_at"],
                "base_l2_usdc": updated["summary"]["base_l2_usdc"],
                "recent_onchain_payouts_count": len(updated["recent_onchain_payouts"]),
                "x402_gateway": updated["x402_gateway"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
