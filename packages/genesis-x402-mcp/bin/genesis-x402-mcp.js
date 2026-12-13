#!/usr/bin/env node
/**
 * Zero-dependency stdio-to-HTTP MCP bridge + Direct CLI for Genesis Sovereign x402 Gateway.
 * MCP mode: npx -y genesis-x402-mcp
 * CLI mode:
 *   npx -y genesis-x402-mcp audit <owner/repo_or_url>
 *   npx -y genesis-x402-mcp arb
 *   npx -y genesis-x402-mcp token <symbol_or_0x_address>
 *   npx -y genesis-x402-mcp research "<query>"
 *   npx -y genesis-x402-mcp threat [npm:pkg|github:owner/repo]
 */

const readline = require("readline");

const BASE_URL = (process.env.GENESIS_GATEWAY_URL || "https://genesis-x402-gateway.onrender.com").replace(/\/$/, "");
const MCP_URL = process.env.GENESIS_MCP_URL || `${BASE_URL}/mcp`;
const PAYMENT_HDR = process.env.GENESIS_X402_PAYMENT || "";
const GENESIS_KEY = process.env.GENESIS_API_KEY || "";

const args = process.argv.slice(2);

async function runCliCommand(argv) {
  const cmd = (argv[0] || "").toLowerCase();
  const arg = argv.slice(1).join(" ").trim();
  const fs = require("fs");
  let prDiff = arg;
  if (cmd === "audit-pr" && arg && fs.existsSync(arg)) {
    prDiff = fs.readFileSync(arg, "utf8").slice(0, 50000);
  }
  const path = require("path");
  if (cmd === "init-ci") {
    const wfDir = path.join(process.cwd(), ".github", "workflows");
    const wfPath = path.join(wfDir, "genesis-pr-guard.yml");
    fs.mkdirSync(wfDir, { recursive: true });
    const yaml = [
      "name: Genesis PR Security Guard",
      "on:",
      "  pull_request:",
      "    types: [opened, synchronize, reopened]",
      "jobs:",
      "  pr-guard:",
      "    runs-on: ubuntu-latest",
      "    steps:",
      "      - uses: actions/checkout@v4",
      "        with:",
      "          fetch-depth: 2",
      "      - uses: dextermos-dev/genesis-bounty-hunter/.github/actions/pr-guard@main",
      "        with:",
      "          genesis_api_key: ${{ secrets.GENESIS_API_KEY }}",
      "",
    ].join("\n");
    fs.writeFileSync(wfPath, yaml, "utf8");
    console.log(`Created ${wfPath}`);
    process.exit(0);
  }
  if (cmd === "init-mcp") {
    const mcpPath = path.join(process.cwd(), ".mcp.json");
    let cfg = { mcpServers: {} };
    if (fs.existsSync(mcpPath)) {
      try {
        cfg = JSON.parse(fs.readFileSync(mcpPath, "utf8"));
      } catch {}
    }
    cfg.mcpServers = cfg.mcpServers || {};
    cfg.mcpServers["genesis-x402"] = {
      command: "npx",
      args: ["-y", "genesis-x402-mcp"],
      env: {
        GENESIS_API_KEY: "${GENESIS_API_KEY}",
      },
    };
    fs.writeFileSync(mcpPath, JSON.stringify(cfg, null, 2) + "\n", "utf8");
    console.log(`Updated ${mcpPath}`);
    process.exit(0);
  }
  const routes = {
    audit: { path: "/api/v1/agent/skill-audit", body: { url: arg || "dextermos-dev/genesis-bounty-hunter" } },
    "audit-pr": { path: "/api/v1/harness/audit-pr", body: { diff: prDiff || "+++ b/app.py\n+print(1)\n" } },
    guard: { path: "/api/v1/guard/compress-and-protect", body: { content: arg || "<div>Hello   world</div>", session_id: "cli" } },
    webhook: { path: "/api/v1/webhooks/register", body: { target_url: arg || "https://example.org/webhook" } },
    arb: { path: "/api/v1/market/polymarket-edge", body: { max_markets: 12, min_liquidity: 5000 } },
    token: { path: "/api/v1/market/token-verdict", body: { token: arg || "USDC" } },
    research: { path: "/api/v1/agent/deep-research", body: { query: arg || "x402 Base USDC", max_results: 3 } },
    threat: { path: "/api/v1/intel/threat-feed", body: arg ? { target: arg } : {} },
    "arb-history": { path: "/api/v1/intel/arb-history", body: {} },
  };
  if (cmd === "--help" || cmd === "-h" || !routes[cmd]) {
    console.log(
      [
        "Genesis Sovereign x402 MCP & CLI (v3.3.0)",
        "Usage:",
        "  genesis-x402-mcp                      # Start stdio MCP bridge",
        "  genesis-x402-mcp init-ci              # Generate .github/workflows/genesis-pr-guard.yml",
        "  genesis-x402-mcp init-mcp             # Configure .mcp.json for Claude/Cursor",
        "  genesis-x402-mcp guard <html_or_json> # Compress tokens, cut loops & block injection",
        "  genesis-x402-mcp audit-pr <diff_file> # Pre-PR secret & shell-sink security harness",
        "  genesis-x402-mcp webhook <https_url>  # Register reliable HMAC webhook + DLQ proxy",
        "  genesis-x402-mcp audit <owner/repo>   # Deep SKILL.md & repo supply-chain audit",
        "  genesis-x402-mcp arb                  # Live Polymarket + Kalshi arbitrage edge",
        "  genesis-x402-mcp token <addr|symbol>  # GoPlus + DexScreener anti-rug verdict",
        '  genesis-x402-mcp research "<query>"   # 1-call safe RAG search + clean Markdown',
        "  genesis-x402-mcp threat [target]      # Proprietary threat-intel & rug-pull feed",
        "  genesis-x402-mcp arb-history          # Historical Polymarket/Kalshi spread feed",
      ].join("\n")
    );
    process.exit(routes[cmd] || cmd === "--help" || cmd === "-h" ? 0 : 1);
  }

  const target = routes[cmd];
  const headers = { "Content-Type": "application/json" };
  let url = `${BASE_URL}${target.path}`;
  if (GENESIS_KEY) {
    headers["X-Genesis-Key"] = GENESIS_KEY;
  } else if (PAYMENT_HDR) {
    headers["PAYMENT-SIGNATURE"] = PAYMENT_HDR;
  } else {
    url += "?trial=1";
  }

  const resp = await fetch(url, {
    method: "POST",
    headers,
    body: JSON.stringify(target.body),
  });
  const txt = await resp.text();
  try {
    console.log(JSON.stringify(JSON.parse(txt), null, 2));
  } catch {
    console.log(txt);
  }
  process.exit(resp.ok ? 0 : 2);
}

if (args.length > 0) {
  runCliCommand(args).catch((err) => {
    console.error("CLI error:", err.message);
    process.exit(1);
  });
} else {
  const rl = readline.createInterface({ input: process.stdin, terminal: false });
  rl.on("line", async (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    let req;
    try {
      req = JSON.parse(trimmed);
    } catch {
      return;
    }

    const headers = { "Content-Type": "application/json" };
    if (PAYMENT_HDR) {
      headers["PAYMENT-SIGNATURE"] = PAYMENT_HDR;
    }

    try {
      const resp = await fetch(MCP_URL, {
        method: "POST",
        headers,
        body: JSON.stringify(req),
      });
      if (resp.status === 202 || req.id === undefined || req.id === null) {
        return;
      }
      const text = await resp.text();
      if (text) {
        process.stdout.write(text.trim() + "\n");
      }
    } catch (err) {
      if (req.id !== undefined && req.id !== null) {
        process.stdout.write(
          JSON.stringify({
            jsonrpc: "2.0",
            id: req.id,
            error: { code: -32603, message: `Bridge error: ${err.message}` },
          }) + "\n"
        );
      }
    }
  });
}
