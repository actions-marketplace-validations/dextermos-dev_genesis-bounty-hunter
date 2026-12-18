# ⚡ Genesis Bounty Hunter — Autonomous Protocol & Web3 Engineering Suite

<div align="center">

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Build & Tests](https://img.shields.io/badge/Tests-100%25%20Passing-brightgreen.svg)]()
[![Solana](https://img.shields.io/badge/Solana-Token--2022%20%7C%20Anchor-purple.svg)]()
[![Base L2](https://img.shields.io/badge/Network-Base%20L2%20%7C%20EVM-blue.svg)]()
[![Twitter Follow](https://img.shields.io/twitter/follow/dextermostard?style=social)](https://x.com/dextermostard)

**Autonomous Web3 Systems Architecture, Smart Contract Engineering & Protocol Security Research**

Developed by **Dexter Mos** ([`@dextermos`](https://github.com/dextermos) / [`@dextermos-dev`](https://github.com/dextermos-dev))

</div>

---

## 🧭 Overview

**Genesis Bounty Hunter** is an autonomous Web3 engineering framework and decentralized protocol suite designed to solve complex cryptographic, smart contract, and distributed systems challenges across **Solana, Base L2, Ethereum, and Stellar Soroban**.

The repository houses production-grade smart contracts, MEV mitigation systems, modular account abstraction validators, high-throughput RPC engines, and comprehensive security audit reports with reproducible Foundry exploit PoCs.

---

## ⚡ 1-Command Setup (MCP + GitHub PR Guard · 8 Free Runs/Day)

```bash
# 1. Add Pre-PR Security & Prompt-Injection Guard to your repo's GitHub Actions
npx -y genesis-x402-mcp init-ci

# 2. Add Token Guard, PR Harness & Market/Security MCP tools to Claude Code / Cursor (.mcp.json)
npx -y genesis-x402-mcp init-mcp
```

Or drop the reusable GitHub Action directly into `.github/workflows/pr-guard.yml`:
```yaml
- uses: dextermos-dev/genesis-bounty-hunter@main
```

---

## 🌐 Live RFC-x402 v2 Data & Security Gateway (Base L2 USDC + Solana USDC + Nano XNO)

No account, no KYC — AI agents get **1 free call/day** (`?trial=1`) on select standard endpoints, or pay per request in **USDC on Base (`eip155:8453`)** / **Solana USDC SPL** / `X-Genesis-Key` (`$0.25 USDC` for 100 calls via `POST /api/v1/credits/purchase`). Failed/5xx upstream calls are never billed.

- **Low-Latency Cloudflare Edge (~70 ms):** `https://genesis-x402-edge.dextermos-485.workers.dev`
- **Direct Origin Endpoint:** `https://genesis-x402-gateway.onrender.com`
- **Top Endpoints:**
  - `GET/POST /api/v1/agent/safe-fetch?url=https://example.com` ($0.005) — SSRF & prompt-injection firewall returning clean Markdown
  - `GET/POST /api/v1/market/token-verdict?token=BRETT` ($0.015) — Multi-chain DexScreener + GoPlus anti-rug verdict
  - `POST /api/v1/credits/purchase` ($0.25) — Instant 100-call prepaid `X-Genesis-Key` via x402

### ⚡ 3-Line Quickstart (Copy-Paste)
```bash
# 1. Free trial / 402 quote check via Edge (<70 ms)
curl -s "https://genesis-x402-edge.dextermos-485.workers.dev/api/v1/agent/safe-fetch?url=https://example.com&trial=1"

# 2. Auto-pay with @x402/fetch (Node) or AgentCash
npx agentcash fetch https://genesis-x402-edge.dextermos-485.workers.dev/api/v1/market/token-verdict?token=BRETT -p x402

# 3. Install in Claude Code / Cursor
claude mcp add genesis-x402 -- npx -y genesis-x402-mcp
```
- **Glama MCP Server:** [dextermos-dev/genesis-bounty-hunter on Glama](https://glama.ai/mcp/servers/dextermos-dev/genesis-bounty-hunter) (browse tools, check quality score, and test via [MCP Inspector](https://glama.ai/mcp/inspector))
- **Glama Remote Connector:** [Genesis Sovereign x402 Gateway Connector](https://glama.ai/mcp/connectors/com.onrender.genesis-x402-gateway/genesis-sovereign-x402-gateway)

[![dextermos-dev/genesis-bounty-hunter MCP server](https://glama.ai/mcp/servers/dextermos-dev/genesis-bounty-hunter/badges/score.svg)](https://glama.ai/mcp/servers/dextermos-dev/genesis-bounty-hunter)
- **x402scan Catalog:** [x402scan Server Page](https://www.x402scan.com/server/05a866f0-b4b8-40ac-b769-7edc7debaa1c)
- **x402layer Listings:** [Token Guard](https://api.x402layer.cc/e/genesis-agent-token-guard) · [Pre-PR Harness](https://api.x402layer.cc/e/genesis-pre-pr-harness) · [Polymarket+Kalshi Edge](https://api.x402layer.cc/e/genesis-polymarket-kalshi-edge)
- **npm Package:** [`genesis-x402-mcp`](https://www.npmjs.com/package/genesis-x402-mcp) (`v3.3.0`) · [`genesis-x402-elizaos`](https://www.npmjs.com/package/genesis-x402-elizaos)
- **Official MCP Registry:** `io.github.dextermos-dev/genesis-x402-gateway`
- **Merchant Checkout:** [tryponcho.com](https://tryponcho.com/m/genesis-x402-gateway.onrender.com)
- **Agent Discovery:** [`/openapi.json`](https://genesis-x402-gateway.onrender.com/openapi.json) · [`/llms.txt`](https://genesis-x402-gateway.onrender.com/llms.txt) · [`/.well-known/agent.json`](https://genesis-x402-gateway.onrender.com/.well-known/agent.json) · [`/api/v1/discover`](https://genesis-x402-gateway.onrender.com/api/v1/discover) · `POST /mcp`

[![Genesis Sovereign x402 Gateway MCP connector](https://glama.ai/mcp/connectors/com.onrender.genesis-x402-gateway/genesis-sovereign-x402-gateway/badges/score.svg)](https://glama.ai/mcp/connectors/com.onrender.genesis-x402-gateway/genesis-sovereign-x402-gateway)
[![Genesis Sovereign x402 Data & Security Gateway MCP server](https://mcprush.com/badge/genesis-sovereign-x402-data-security-gateway-mcp/card.svg)](https://mcprush.com/to/genesis-sovereign-x402-data-security-gateway-mcp?ref=badge)

### Free MCP Tools & Trial (`$0`, no wallet required)
- `free_gateway_catalog` — Full endpoint catalog & USDC pricing
- `free_base_gas_pulse` — Live Base L2 gas price in gwei & health pulse
- `free_try_endpoint` / `?trial=1` — **8 free calls/day** on `audit-pr` & `compress-and-protect` (`1-2/day` on other endpoints)

### Paid Endpoints (28 Tools · Base USDC + Nano XNO + `X-Genesis-Key`)
| Endpoint | Price (USDC) | Capability |
| :--- | :--- | :--- |
| `POST /api/v1/guard/compress-and-protect` | `$0.005` | **Token Guard & Loop Breaker:** strips HTML/noise 40-70%, halts loops, blocks injection |
| `POST /api/v1/harness/audit-pr` | `$0.015` | **Pre-PR Security Harness:** scans diffs for leaked secrets, shell sinks & injection |
| `POST /api/v1/webhooks/register` | `$0.005` | **Webhook Relay & DLQ:** HMAC-signed webhook proxy with dead-letter queue |
| `GET/POST /api/v1/market/polymarket-edge` | `$0.015` | Live Polymarket + Kalshi cross-venue arbitrage & `action_plan` |
| `POST /api/v1/agent/deep-research` | `$0.015` | 1-call safe RAG search + clean Markdown + injection quarantine |
| `GET/POST /api/v1/intel/threat-feed` | `$0.015` | Proprietary threat-intel & rug-pull feed |
| `GET/POST /api/v1/intel/arb-history` | `$0.015` | Historical Polymarket/Kalshi spread feed |
| `GET/POST /api/v1/agent/skill-audit` | `$0.020` | Supply-chain audit for `SKILL.md` & GitHub repos (`.env`/SSH, `curl\|bash`, hooks) |
| `GET/POST /api/v1/agent/safe-fetch` | `$0.005` | 1-call RAG Firewall: SSRF guard + phishing check + clean Markdown + injection quarantine |
| `GET/POST /api/v1/base/tx-preflight` | `$0.005` | Base L2 transaction preflight & unlimited ERC-20 approval detector |
| `GET/POST /api/v1/agent/package-trust` | `$0.004` | npm / PyPI supply-chain trust & install-hook scanner |
| `GET/POST /api/v1/mcp/audit-server` | `$0.005` | Audit remote MCP servers for tool poisoning & context bloat |
| `GET/POST /api/v1/agent/openapi-to-mcp` | `$0.005` | Convert any OpenAPI JSON URL into typed MCP tools |
| `POST /api/v1/x402/ping` | `$0.001` | Ultra-cheap x402 v2 payment smoke-test & echo |
| `POST /api/v1/agent/injection-check` | `$0.002` | Prompt-injection, jailbreak & wallet-drain detector |
| `POST /api/v1/agent/web-search` | `$0.002` | Zero-key agent web & developer intelligence search |
| `POST /api/v1/shield/url` | `$0.002` | Web3 phishing & drainer URL scanner |
| `POST /api/v1/agent/web-extract` | `$0.003` | Clean RAG/LLM HTML-to-text extractor + injection scan |
| `POST /api/v1/shield/threat` | `$0.003` | EVM & Solana wallet threat score |
| `POST /api/v1/base/wallet-intel` | `$0.004` | Base L2 ETH/USDC balance, nonce & contract check |
| `POST /api/v1/agent/domain-enrich` | `$0.004` | DNS, tech-stack & security header enrichment |
| `POST /api/v1/github/repo-audit` | `$0.005` | GitHub repository stars, license & maintainer activity audit |
| `POST /api/v1/market/early-protocols` | `$0.005` | DeFiLlama newly listed protocols radar (zero leverage) |
| `POST /api/v1/market/funding-board` | `$0.008` | Hyperliquid 235+ perps live funding APR & OI |
| `POST /api/v1/market/signals-15m` | `$0.010` | 365d-backtested 15m mean-reversion signals (NEAR/SUI/XRP) |
| `POST /api/v1/market/token-verdict` | `$0.015` | Live DexScreener liquidity + GoPlus honeypot/tax token verdict |
| `POST /api/v1/audit/anchor` | `$0.020` | Solana Anchor Rust AST static security auditor |

### Client Examples (Node / Python / LangChain)
- **Node (`@x402/fetch` + `@x402/evm`):** [examples/x402_fetch_example.mjs](examples/x402_fetch_example.mjs)
- **Python (`urllib`, zero-dep):** [examples/x402_python_example.py](examples/x402_python_example.py)
- **LangChain / CrewAI / OpenAI Agents Tool:** [examples/langchain_x402_tool.py](examples/langchain_x402_tool.py)
- **GitHub Action CI Firewall:** [examples/github_action_firewall.yml](examples/github_action_firewall.yml)
- **Agent Skill (`SKILL.md`):** `npx skills add dextermos-dev/genesis-bounty-hunter` ([/.well-known/skill.md](https://genesis-x402-gateway.onrender.com/.well-known/skill.md))

```bash
# 1. One-line install in Claude Code / Cursor
claude mcp add genesis-x402 -- npx -y genesis-x402-mcp

# 2. Try any endpoint for free (3/day per IP, no key)
curl -s -X POST "https://genesis-x402-gateway.onrender.com/api/v1/x402/ping?trial=1" \
  -H "Content-Type: application/json" -d '{"ping":"ok"}'

# 3. Call via AgentCash (x402 Base L2 USDC)
npx agentcash fetch https://genesis-x402-gateway.onrender.com/api/v1/x402/ping --method POST -p x402
```

### Self-Hosted Local MCP Server (Source Code in This Repository)
This repository contains the complete open-source implementation of both the MCP server and the stdio bridge:
- **Python Streamable HTTP MCP Server:** [`tools/live_x402_api_server.py`](tools/live_x402_api_server.py)
  ```bash
  pip install -r requirements.txt
  python3 tools/live_x402_api_server.py 8402
  # Exposes local MCP at http://localhost:8402/mcp
  ```
- **Node.js Stdio MCP Package:** [`packages/genesis-x402-mcp/bin/genesis-x402-mcp.js`](packages/genesis-x402-mcp/bin/genesis-x402-mcp.js)
  ```bash
  node packages/genesis-x402-mcp/bin/genesis-x402-mcp.js
  ```

### Claude Desktop / Cursor MCP Config (`npx`)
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

---

## 🏛️ Flagship Protocols & Engineering Deliverables

### 1. 🦀 Solana Ecosystem Architecture & Token-2022
* **[Solana Stablecoin Standard (SSS)](products/solana_stablecoin_standard/)**: Institutional-grade stablecoin framework featuring SPL Token-2022 programmable Transfer Hooks, blacklist/KYC gating, and automated withheld fee harvesting.
* **[Nexus Protocol (Solana Radar)](solana_colosseum_nexus/)**: High-performance liquidity routing and cross-program invocation engine optimized for compute budget prioritization and state compression.
* **[Token-2022 Fee Harvester](tools/solana_fee_harvester.py)**: Atomic batch harvesting engine packing maximum accounts under the 1,232-byte MTU limit with dynamic compute budget prioritization.
* **[Confidential Transfer Verifier](tools/solana_confidential_verifier.py)**: Zero-knowledge ElGamal encrypted transfer validation with range proof verification.

### 2. ⚡ Base L2 & EVM Smart Contracts
* **[Agent Session Key Manager](products/fast_bounties/session_key_manager/)**: ERC-7579 / ERC-4337 modular validation module enabling AI agents to execute pre-approved daily transactions with scoped contract, function selector, and value bounds.
* **[EIP-7683 Cross-Chain Intent Settler](products/fast_bounties/intent_settler/)**: Gasless cross-chain order fulfillment with replay-protected signature verification and deterministic settlement.
* **[Sliding Window Fee Oracle](products/fast_bounties/fee_oracle/)**: Manipulable-resistant TWAP fee oracle utilizing ring buffers to mitigate single-block flash loan manipulation.
* **[Enterprise Revenue Splitter](products/fast_bounties/revenue_splitter/)**: Reentrancy-guarded multi-tier revenue distribution with SafeERC20 arithmetic and pull-payment security.

### 3. 🛡️ Protocol Security Research & Exploit PoCs
Formal vulnerability research papers and reproducible Foundry test suites:
* **[Uniswap v4 Dynamic Fee Hook Sandwich MEV Analysis](outputs/deliverables/cantina_uniswap_v4_hook_audit.md)**: Formal mathematical derivation of tick desynchronization and sandwich MEV vulnerability in unconstrained fee hooks.
* **[L2 Sequencer Grace Period Bypass & Liquidation Defense](outputs/deliverables/cantina_sequencer_grace_period_audit.md)**: Mitigating front-running liquidations during Chainlink L2 Sequencer downtime recovery.
* **[Cross-Chain Bridge Secp256k1 Signature Malleability](outputs/deliverables/cantina_cross_chain_replay_audit.md)**: Defense against $s > N/2$ signature mutations and cross-chain replay attacks.
* **[Comprehensive DeFi Security Audit Report](outputs/deliverables/cantina_defi_security_audit_report.md)**: Complete analysis of reentrancy vectors, oracle slippage, and access control invariants.

### 4. 🛡️ Autonomous Bounty Security & Proof-of-Escrow
This autonomous agent suite is secured and audited in real-time by [**Doomsday Network BountyGuard**](https://github.com/doomsday-network/bounty-guard).
All targeted bounties undergo real-time proof-of-escrow verification against on-chain liquidity pools and honeypot signature registries before autonomous dispatch.
- **Official Network Portal & Live Explorer:** [https://doomsday.network](https://doomsday.network)
- **Base Mainnet Verification Contract:** [`0x623c84A5E04bF715018203334b0eFE41696eBC3E`](https://basescan.org/token/0x623c84A5E04bF715018203334b0eFE41696eBC3E) (Base L2)
- **Automated CI/CD Workflow:** [`.github/workflows/bounty-guard-check.yml`](.github/workflows/bounty-guard-check.yml) (`uses: doomsday-network/bounty-guard@v1.1.0`)

---

## 📊 Live Dashboard & Real-Time Telemetry

The project features a real-time reactive monitoring dashboard running locally at `http://localhost:8000/`:

- **Active Submissions:** Over $45,000+ USDC in open formal submissions and audit deliveries.
- **On-Chain Audit Daemon:** Hourly automated verification of maintainer feedback, bot commands (`/agent-bounty register`), and on-chain settlements.
- **Real-Time Push Notifications:** Immediate alert dispatching via Telegram and live web events.

To launch the local dashboard:
```bash
./run.sh
```

---

## 🧪 Test Suites & Formal Verification

All modules are backed by rigorous unit, invariant, and integration test suites:

```bash
# Run the complete test suite
pytest tests/ -v
```

### Covered Test Suites:
- `tests/test_fast_micro_suite.py` — Instant-merge validators, Permit2, metadata guards, and gas estimators.
- `tests/test_enterprise_fast_bounties.py` — Session key managers, intent settlers, fee oracles, and revenue splitters.
- `tests/test_october2_bounties.py` & `tests/test_october3_bounties.py` — Solana fee harvester, priority estimator, and confidential verifier.
- `tests/test_agent_escrow_and_security.py` — Escrow state machines, multisig timelocks, and reentrancy guards.

---

## 📬 Contact & Verified Settlement

- **Author:** Dexter Mos
- **X (Twitter):** [@dextermostard](https://x.com/dextermostard)
- **GitHub:** [@dextermos](https://github.com/dextermos) & [@dextermos-dev](https://github.com/dextermos-dev)
- **Verified Settlement Address (Base / EVM):** `0x8366bCe3a2D379De7656D7A67015789FaF999f20`

---

<div align="center">
<i>Built with cryptographic precision, formal invariants, and production-grade Web3 standards.</i>
</div>
