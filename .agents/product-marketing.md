# Product Marketing Context — Genesis Sovereign x402

## Product Overview
- **Name:** Genesis Sovereign x402 Gateway
- **Live Edge URL:** `https://genesis-x402-edge.dextermos-485.workers.dev/`
- **Origin URL:** `https://genesis-x402-gateway.onrender.com`
- **MCP Package:** `npx -y genesis-x402-mcp` (`v3.3.1`, 19 MCP tools, 36 HTTP endpoints)
- **GitHub Repo:** `https://github.com/dextermos-dev/genesis-bounty-hunter`
- **n8n Template:** `https://genesis-x402-edge.dextermos-485.workers.dev/n8n-template.json`

## Core Positioning & Value Proposition
- **Primary Wedge (Human / SaaS Buyers):** Instant **AEO AI-Readiness Auditor** (`ChatGPT`, `Claude`, `Perplexity`) with **Competitor Benchmarking** and copy-paste remediation (`/llms.txt`, `robots.txt`, `Schema.org` JSON-LD).
- **Secondary Wedges (Engineers / Agents):**
  1. **B2B Domain & Lead Enricher** (`/api/v1/agent/domain-enrich` + n8n workflow).
  2. **LLM Compute Price Arbitrage** (`/api/v1/market/llm-compute-index`, 200+ models).
  3. **Web3 & Agent Security Firewall** (`safe-fetch`, `injection-check`, `tx-preflight`, `token-verdict`) with deterministic SHA-256 + HMAC-SHA256 `audit_receipt` on every `200 OK` response.

## Ideal Customer Profiles (ICP)
1. **SaaS Founders & Growth Marketers:** Want to know why ChatGPT/Perplexity cites competitors instead of them, and want ready-to-deploy `/llms.txt` + `robots.txt` + `JSON-LD` fixes without `$139/mo` subscriptions.
2. **AI Agent Builders & Automation Engineers (n8n / Claude Code / Cursor):** Need pay-per-request APIs (`$0.001–$0.10`) or prepaid keys (`$0.25` for 100 calls, `$29` for 5,000 calls) with zero account creation and zero KYC.

## Pricing & Payment Rails (Strictly Zero-KYC)
- **Free Trial:** `?trial=1` (2 calls/day on AEO Audit & Domain Enrich; remediation fixes locked on AEO trial).
- **Micro Starter:** `$0.25 USDC` = 100 calls (`X-Genesis-Key`).
- **Team 5K:** `$29 USDC` = 5,000 calls.
- **Pro 25K:** `$99 USDC` = 25,000 calls.
- **Settlement:** Base L2 USDC (`0x8366bCe3a2D379De7656D7A67015789FaF999f20`), Solana USDC SPL (`GLKpgANMTt8tJpTDVuzqi3ESuYivrgciKvwqSX5Hvb7K`), Nano (`XNO`), Jumper multi-chain bridge, Uniswap Base swap.

## Verified Proof Points
- Live AEO benchmark across 10 US SaaS startups (from AI Lounge Customer Finder): **6 out of 10 scored C or D (30–60/100)** (`trinio.ai` 30/100 D, `bext360.com` 45/100 D, `paige.ai` 50/100 C, `vivity.ai` 50/100 C).
- Public tech benchmark: `Supabase 95/100 (A)`, `Coinbase 75/100 (B)`, `Anthropic 70/100 (B)`, `Stripe 65/100 (C)`, `Vercel 65/100 (C)`, `n8n 55/100 (C)`.
