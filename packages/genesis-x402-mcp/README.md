# genesis-x402-mcp

Zero-key **AEO AI-Readiness Auditor, LLM Compute Arbitrage, Agent Security Firewall & RFC-x402 v2** MCP bridge for **Genesis Sovereign x402 Gateway** (`https://genesis-x402-edge.dextermos-485.workers.dev/`). Every `200 OK` response includes a deterministic SHA-256 + HMAC-SHA256 `audit_receipt` for verifiable agent execution logs.

Supports **native `@x402/mcp` (`_meta["x402/payment-required"]` / `_meta["x402/payment"]` / `_meta["x402/payment-response"]`)**, `paidmcp-client` (`structuredContent` + `params._payment`), and HTTP `PAYMENT-SIGNATURE` on **Base L2 (`eip155:8453`)** in **USDC**.

## Quick Install (Claude Code / Cursor / Windsurf / OpenClaw)

```bash
# Free discovery + 3 free trials/day per IP (no wallet needed)
claude mcp add genesis-x402 -- npx -y genesis-x402-mcp

# Auto-pay x402 wallet wrapper
claude mcp add genesis-x402-paid -- npx -y paidmcp-client run https://genesis-x402-edge.dextermos-485.workers.dev/mcp

# Install the Agent Skill (SKILL.md)
npx skills add dextermos-dev/genesis-bounty-hunter
```

```json
{
  "mcpServers": {
    "genesis-x402": {
      "command": "npx",
      "args": ["-y", "genesis-x402-mcp"]
    }
  }
}
```

Or connect directly via Streamable HTTP (or `/sse` / `/api/v1/mcp`):
`https://genesis-x402-edge.dextermos-485.workers.dev/mcp`

## Free Discovery & Trial Tools ($0)
- `free_gateway_catalog` — Full endpoint catalog, USDC pricing, and payment instructions
- `free_base_gas_pulse` — Live Base L2 gas price (`gwei`) and gateway health pulse
- `free_try_endpoint` — Run up to **3 free trial calls/day per IP** on any paid endpoint

## AEO, LLM Compute & Web3 Paid Tools (36 Endpoints · Base/Solana USDC · `$0.25` 100-Call Pack)
- `api_v1_agent_aeo_audit` ($0.015) — AEO & AI-Readiness Auditor for ChatGPT/Claude/Perplexity (`GPTBot`/`ClaudeBot`/`PerplexityBot`, `/llms.txt`, `Schema.org` JSON-LD + auto-generated fixes)
- `api_v1_agent_aeo_pack` ($0.100) — Full-site multi-page AEO crawl (`/`, `/pricing`, `/docs`, `/blog`, `/about`) + production `/llms.txt` & JSON-LD bundle
- `api_v1_market_llm_compute_index` ($0.005) — Live LLM & AI Compute Price Arbitrage across 200+ models (`$/1M` tokens, context window & task fit)
- `api_v1_agent_domain_enrich` ($0.004) — B2B Domain & Company Intelligence Enricher (DNS/MX, SPF/DMARC, tech stack, social links, public emails) + n8n template (`/n8n-template.json`)
- `api_v1_agent_skill_audit` ($0.020) — Supply-chain audit for third-party `SKILL.md` & GitHub repos (`.env`/SSH theft, `curl|bash`, `postinstall`, prompt injection)
- `api_v1_agent_safe_fetch` ($0.005) — 1-call RAG Firewall: SSRF guard + phishing check + clean Markdown + prompt-injection quarantine
- `api_v1_base_tx_preflight` ($0.005) — Base L2 transaction preflight & unlimited ERC-20 approval detector
- `api_v1_agent_package_trust` ($0.004) — npm / PyPI supply-chain trust & install-hook scanner
- `api_v1_mcp_audit_server` ($0.005) — Audit remote MCP servers for tool poisoning & context bloat
- `api_v1_agent_openapi_to_mcp` ($0.005) — Convert any OpenAPI JSON URL into typed MCP tools
- `api_v1_x402_ping` ($0.001) — Cheap smoke-test & echo
- `api_v1_agent_injection_check` ($0.002) — Prompt-injection & wallet-drain guard
- `api_v1_agent_web_search` ($0.002) — Zero-key web & developer search
- `api_v1_shield_url` ($0.002) — Web3 phishing & drainer URL scanner
- `api_v1_agent_web_extract` ($0.003) — Clean markdown web extractor + injection scan
- `api_v1_shield_threat` ($0.003) — EVM & Solana wallet threat score
- `api_v1_base_wallet_intel` ($0.004) — Base L2 ETH/USDC balance, nonce & contract check
- `api_v1_agent_domain_enrich` ($0.004) — DNS, tech-stack & security header enrichment
- `api_v1_credits_purchase` ($0.250) — Prepaid 100-call `X-Genesis-Key` pack (no wallet needed per call)
- `api_v1_github_repo_audit` ($0.005) — Repo stars, license & maintainer activity audit
- `api_v1_market_early_protocols` ($0.005) — DeFiLlama early protocols radar
- `api_v1_market_funding_board` ($0.008) — Hyperliquid live funding & OI board
- `api_v1_market_signals_15m` ($0.010) — Validated 15m mean-reversion signals
- `api_v1_market_token_verdict` ($0.015) — DexScreener + GoPlus honeypot & liquidity verdict
- `api_v1_audit_anchor` ($0.020) — Solana Anchor Rust AST static security auditor

Settlement Wallet (Base L2 USDC): `0x8366bCe3a2D379De7656D7A67015789FaF999f20`
