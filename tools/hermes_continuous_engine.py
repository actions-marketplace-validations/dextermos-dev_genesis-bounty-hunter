#!/usr/bin/env python3
"""Módulo de Mejora Continua y Toma de Decisiones ROI para Hermes 24/7."""

from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KPI_STATE_PATH = os.path.join(PROJECT_ROOT, "data", "hermes_kpi_state.json")
DASHBOARD_DATA_PATH = os.path.join(PROJECT_ROOT, "dashboard", "data.json")


def _get_json(url: str, timeout: int = 15) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "GenesisHermesEngine/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", errors="ignore"))


def analyze_x402dash_gaps() -> Dict[str, Any]:
    """Audita cómo nos indexa x402dash.com buscando nuestros endpoints Edge y Render."""
    edge_rows: List[Dict[str, Any]] = []
    render_rows: List[Dict[str, Any]] = []
    for offset in (0, 100, 200):
        try:
            res = _get_json(f"https://api.x402dash.com/v1/endpoints?limit=100&offset={offset}")
            items = res if isinstance(res, list) else res.get("endpoints", res.get("data", res.get("items", [])))
            if not items:
                break
            for it in items:
                u = str(it.get("url", ""))
                if "genesis-x402-edge.dextermos-485.workers.dev" in u:
                    edge_rows.append(it)
                elif "genesis-x402-gateway.onrender.com" in u:
                    render_rows.append(it)
        except Exception:
            break

    non_get_query = [
        it.get("url")
        for it in edge_rows
        if it.get("request_shape") not in ("get-query", None) or it.get("integration_readiness") != "ready_now"
    ]
    slow_edge = [
        {"url": it.get("url"), "avg_latency_ms": it.get("avg_latency_ms")}
        for it in edge_rows
        if float(it.get("avg_latency_ms") or 0) > 250.0
    ]
    return {
        "edge_indexed": len(edge_rows),
        "render_indexed": len(render_rows),
        "non_ready_or_non_get_query": non_get_query[:15],
        "slow_edge_over_250ms": slow_edge[:10],
    }


def fetch_competitor_benchmark() -> Dict[str, Any]:
    """Inspecciona en vivo qué están haciendo hoy los líderes de x402dash.com y competidores de BYTEX."""
    x402_top: List[Dict[str, Any]] = []
    try:
        res = _get_json("https://api.x402dash.com/v1/endpoints?limit=15")
        items = res if isinstance(res, list) else res.get("endpoints", res.get("data", res.get("items", [])))
        for it in items[:8]:
            x402_top.append({
                "url": it.get("url"),
                "liveness_score": it.get("liveness_score"),
                "avg_latency_ms": it.get("avg_latency_ms"),
                "request_shape": it.get("request_shape"),
                "integration_readiness": it.get("integration_readiness"),
                "category": it.get("ai_category") or it.get("category"),
            })
    except Exception:
        pass

    bytex_recent_competitors: List[str] = []
    try:
        items = _get_json("https://api.github.com/repos/BYTEX-TRADE/bytex/issues?state=open&sort=created&direction=desc&per_page=15")
        for it in items:
            author = (it.get("user") or {}).get("login", "")
            if author and author != "dextermos-dev":
                bytex_recent_competitors.append(f"#{it.get('number')} ({author}): {str(it.get('title', ''))[:55]}")
    except Exception:
        pass

    return {
        "x402dash_top_leaders": x402_top[:5],
        "bytex_latest_competitor_submissions": bytex_recent_competitors[:6],
    }


def check_distribution_prs() -> List[Dict[str, Any]]:
    """Verifica el estado real en GitHub de los PRs de distribución externa de x402."""
    prs = [
        ("punkpeye/awesome-mcp-servers", 22480),
        ("punkpeye/awesome-remote-mcp-servers", 7837),
        ("X402blockchains/awesome-x402", 49),
        ("stacklok/toolhive-catalog", 2227),
        ("chatmcp/mcpso", 10152),
        ("Drudley/indexagentica", 124),
        ("satohubai/onchain-agents", 61),
        ("SecretiveShell/Awesome-llms-txt", 842),
        ("scadastrangelove/awesome-ai-security-tools", 436),
        ("PayAINetwork/payai-website", 164),
    ]
    token = os.getenv("GITHUB_TOKEN", "")
    headers = {"User-Agent": "GenesisHermesEngine/1.0"}
    if token:
        headers["Authorization"] = f"token {token}"
    results: List[Dict[str, Any]] = []
    for repo, num in prs:
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{repo}/issues/{num}", headers=headers)
            with urllib.request.urlopen(req, timeout=10) as r:
                it = json.loads(r.read().decode("utf-8", errors="ignore"))
            results.append({
                "repo": f"{repo}#{num}",
                "state": it.get("state"),
                "comments": it.get("comments", 0),
                "updated_at": str(it.get("updated_at", ""))[:10],
            })
        except Exception:
            results.append({"repo": f"{repo}#{num}", "state": "error"})
    return results


def scan_live_zero_kyc_radar() -> List[Dict[str, Any]]:
    """Escaneo continuo de bounties Zero-KYC sin competencia en GitHub."""
    token = os.getenv("GITHUB_TOKEN", "")
    headers = {"User-Agent": "GenesisHermesEngine/1.0"}
    if token:
        headers["Authorization"] = f"token {token}"
    candidates: List[Dict[str, Any]] = []
    queries = [
        "is:issue is:open no:assignee \"bounty\" \"USDC\" comments:<4 sort:created-desc",
        "is:issue is:open no:assignee label:bounty comments:<3 sort:created-desc",
    ]
    seen = set()
    for q in queries:
        try:
            url = f"https://api.github.com/search/issues?q={urllib.parse.quote(q)}&per_page=10"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=12) as r:
                res = json.loads(r.read().decode("utf-8", errors="ignore"))
            for it in res.get("items", []):
                u = it.get("html_url", "")
                if u in seen or it.get("pull_request"):
                    continue
                if any(b in u.lower() for b in (
                    "bounty-plaza", "bounty-board", "articles-2026", "drips", "stellar",
                    "bountyscout", "claudeearnself", "sn-monetization-runtime", "misakanet",
                    "payai-website/issues/164",
                )):
                    continue
                title_txt = it.get("title", "")
                if any(k in title_txt.lower() for k in ("[bounty claim]", "[docs bounty proposal]", "[demand]", "[radar]")):
                    continue
                seen.add(u)
                candidates.append({
                    "url": u,
                    "title": title_txt[:90],
                    "comments": it.get("comments", 0),
                    "created_at": str(it.get("created_at", ""))[:10],
                })
        except Exception:
            continue
    out_path = os.path.join(os.path.dirname(KPI_STATE_PATH), "hermes_bounty_candidates.json")
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump({"updated_at": datetime.now(timezone.utc).isoformat(), "candidates": candidates[:12]}, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    return candidates[:12]


def check_virtuals_acp_health() -> Dict[str, Any]:
    """Verifica si el vendedor Virtuals ACP está activo en Base Mainnet."""
    import subprocess
    alive = False
    try:
        p = subprocess.run(["pgrep", "-f", "virtuals_acp/seller.mjs"], capture_output=True, text=True)
        alive = p.returncode == 0 and bool(p.stdout.strip())
    except Exception:
        alive = False
    return {"seller_daemon_alive": alive, "wallet": "0xe1c4cbd10524c48319d0936764fea6886b3038f6"}


def run_engine() -> Dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    dash = {}
    if os.path.exists(DASHBOARD_DATA_PATH):
        with open(DASHBOARD_DATA_PATH, "r", encoding="utf-8") as f:
            dash = json.load(f)

    try:
        live_stats = _get_json("https://genesis-x402-gateway.onrender.com/stats")
    except Exception:
        live_stats = {}

    gw_dash = dash.get("x402_gateway") or {}
    wa = dash.get("wallet_audit") or {}
    total_wallets_usd = round(float(wa.get("total_liquid_usd") or 0.0), 4)
    base_bounties_usdc = float((wa.get("settlement_wallet_0x8366") or {}).get("usdc_base") or 0.0)

    paid_endpoints = gw_dash.get("paid_endpoints") or {}
    paid_non_ping = sum(int(v) for k, v in paid_endpoints.items() if k != "/api/v1/x402/ping")
    user_agents = live_stats.get("recent_user_agents") or []
    bot_keywords = ("bot", "crawler", "probe", "prober", "verifier", "monitor", "indexer", "oracle", "check", "scanner")
    bot_ua_count = sum(1 for ua in user_agents if any(b in str(ua).lower() for b in bot_keywords))
    bot_ratio_pct = round((bot_ua_count / len(user_agents)) * 100.0, 1) if user_agents else 0.0

    snapshot = {
        "timestamp": now,
        "base_bounties_usdc": round(base_bounties_usdc, 6),
        "all_wallets_usd": total_wallets_usd,
        "x402_paid_calls_total": int(gw_dash.get("total_paid_calls") or 0),
        "x402_paid_non_ping_calls": paid_non_ping,
        "x402_revenue_usd_total": float(gw_dash.get("revenue_collected_usd") or 0.0),
        "x402_requests_session": int(live_stats.get("total_requests") or 0),
        "x402_mcp_hits_session": int(live_stats.get("mcp_hits") or 0),
        "x402_challenges_session": int(live_stats.get("x402_challenges_issued") or 0),
        "bot_traffic_sample_pct": bot_ratio_pct,
    }

    prev_state: Dict[str, Any] = {"history": []}
    if os.path.exists(KPI_STATE_PATH):
        try:
            with open(KPI_STATE_PATH, "r", encoding="utf-8") as f:
                prev_state = json.load(f)
        except Exception:
            prev_state = {"history": []}

    prev_snap = prev_state["history"][0] if prev_state.get("history") else snapshot
    deltas = {
        "delta_bounties_usdc": round(snapshot["base_bounties_usdc"] - float(prev_snap.get("base_bounties_usdc") or 0.0), 6),
        "delta_wallets_usd": round(snapshot["all_wallets_usd"] - float(prev_snap.get("all_wallets_usd") or 0.0), 4),
        "delta_x402_paid_calls": snapshot["x402_paid_calls_total"] - int(prev_snap.get("x402_paid_calls_total") or 0),
        "delta_x402_revenue_usd": round(snapshot["x402_revenue_usd_total"] - float(prev_snap.get("x402_revenue_usd_total") or 0.0), 6),
    }

    dash_gaps = analyze_x402dash_gaps()
    comp_bench = fetch_competitor_benchmark()
    dist_prs = check_distribution_prs()
    zero_kyc_radar = scan_live_zero_kyc_radar()
    acp_health = check_virtuals_acp_health()
    open_dist = [p["repo"] for p in dist_prs if p.get("state") == "open"]
    recommendations: List[str] = []
    if paid_non_ping == 0:
        recommendations.append(
            f"ALERTA AUTO-ESCALADO: 0 compras reales en endpoints de valor ({snapshot['x402_paid_calls_total']} pagos fueron /ping y {bot_ratio_pct}% del tráfico muestreado son bots). Priorizar canales externos ({len(open_dist)} abiertos) y endpoints de valor (token-verdict, safe-fetch, credits/purchase)."
        )
    if not acp_health["seller_daemon_alive"]:
        recommendations.append("ALERTA ACP: virtuals_acp/seller.mjs no está activo; reiniciar daemon.")
    if deltas["delta_x402_paid_calls"] == 0:
        recommendations.append(
            "PRIORIDAD DISTRIBUCIÓN: Ejecutar siguiente tarea de data/x402_growth_backlog.json (x402-dist-03: abrir PR real en un nuevo directorio MCP/x402 activo) o añadir integraciones que traigan compradores humanos/agentes reales."
        )
    if dash_gaps["non_ready_or_non_get_query"]:
        recommendations.append(
            f"PRIORIDAD 2 (x402dash): {len(dash_gaps['non_ready_or_non_get_query'])} endpoints necesitan ajuste get-query/ready_now."
        )
    if dash_gaps["slow_edge_over_250ms"]:
        recommendations.append(
            f"PRIORIDAD 3 (Edge): {len(dash_gaps['slow_edge_over_250ms'])} rutas con latencia >250ms -> ejecutar warmup_edge.py o optimizar cache en worker.js."
        )
    recommendations.append(
        "PRIORIDAD 4 (Bounties): Vigilar BYTEX-TRADE/bytex (21 envíos) y Chain-Love; si hay bounty Zero-KYC nuevo (<21d, 0 PRs), implementar + abrir PR con 0x8366bCe3a2D379De7656D7A67015789FaF999f20."
    )

    out = {
        "updated_at": now,
        "latest": snapshot,
        "deltas_vs_previous": deltas,
        "x402dash_audit": dash_gaps,
        "distribution_prs": dist_prs,
        "competitor_benchmark": comp_bench,
        "zero_kyc_radar_count": len(zero_kyc_radar),
        "zero_kyc_radar_top": zero_kyc_radar[:5],
        "virtuals_acp": acp_health,
        "next_best_actions": recommendations,
        "history": ([snapshot] + prev_state.get("history", []))[:48],
    }
    os.makedirs(os.path.dirname(KPI_STATE_PATH), exist_ok=True)
    with open(KPI_STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    print(json.dumps({
        "latest": snapshot,
        "deltas_vs_previous": deltas,
        "distribution_prs": dist_prs,
        "x402dash_audit": dash_gaps,
        "competitor_benchmark": comp_bench,
        "zero_kyc_radar_top": zero_kyc_radar[:5],
        "virtuals_acp": acp_health,
        "next_best_actions": recommendations,
    }, indent=2, ensure_ascii=False))
    return out


if __name__ == "__main__":
    run_engine()
