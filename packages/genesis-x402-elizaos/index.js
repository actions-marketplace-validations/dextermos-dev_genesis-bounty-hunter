const GATEWAY_URL = "https://genesis-x402-gateway.onrender.com";

function createGenesisX402Caller(options = {}) {
  const gatewayUrl = (options.gatewayUrl || GATEWAY_URL).replace(/\/$/, "");
  const paidFetch = options.paidFetch || null;

  return async function callGenesisEndpoint(endpoint, body = {}) {
    if (paidFetch) {
      const res = await paidFetch(`${gatewayUrl}${endpoint}?compact=1`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      return res.json();
    }
    const res = await fetch(`${gatewayUrl}${endpoint}?trial=1`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return res.json();
  };
}

const genesisX402Plugin = {
  name: "genesis-x402-gateway",
  description:
    "Base L2 USDC pay-per-call Polymarket+Kalshi arbitrage, GoPlus anti-rug token verdicts, deep RAG research, and AI supply-chain threat intel.",
  actions: [
    {
      name: "GENESIS_POLYMARKET_KALSHI_EDGE",
      description: "Live Polymarket CLOB + Kalshi orderbooks & executable cross-venue arbitrage plan.",
      endpoint: "/api/v1/market/polymarket-edge",
      priceUsdc: 0.015,
    },
    {
      name: "GENESIS_TOKEN_VERDICT",
      description: "DexScreener + GoPlus anti-rug honeypot, swap tax, and LP lock verdict.",
      endpoint: "/api/v1/market/token-verdict",
      priceUsdc: 0.015,
    },
    {
      name: "GENESIS_THREAT_FEED",
      description: "Proprietary AI agent threat-intel & rug-pull version diff feed.",
      endpoint: "/api/v1/intel/threat-feed",
      priceUsdc: 0.015,
    },
    {
      name: "GENESIS_ARB_HISTORY",
      description: "Historical Polymarket + Kalshi spread & divergence telemetry.",
      endpoint: "/api/v1/intel/arb-history",
      priceUsdc: 0.015,
    },
    {
      name: "GENESIS_DEEP_RESEARCH",
      description: "1-call safe RAG search + JS-fallback Markdown fetch + injection quarantine.",
      endpoint: "/api/v1/agent/deep-research",
      priceUsdc: 0.015,
    },
  ],
};

module.exports = { createGenesisX402Caller, genesisX402Plugin };
