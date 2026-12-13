/**
 * Genesis Sovereign x402 Gateway — ElizaOS / Base Agent Plugin
 *
 * Drop-in x402 actions for autonomous agents on Base L2 (USDC):
 *  - GENESIS_POLYMARKET_KALSHI_EDGE ($0.015 USDC)
 *  - GENESIS_TOKEN_VERDICT ($0.015 USDC)
 *  - GENESIS_SKILL_AUDIT ($0.020 USDC)
 *  - GENESIS_SAFE_FETCH ($0.005 USDC)
 *
 * Install deps: npm install @x402/fetch @x402/evm viem
 */

import { x402Client, wrapFetchWithPayment } from "@x402/fetch";
import { ExactEvmScheme } from "@x402/evm";
import { privateKeyToAccount } from "viem/accounts";

const GATEWAY_URL = "https://genesis-x402-gateway.onrender.com";

export function createGenesisX402Fetch(privateKeyHex?: `0x${string}`) {
  if (!privateKeyHex) {
    // Free-trial mode (?trial=1): 1-2 free calls/day per IP, no wallet needed
    return async (path: string, body: Record<string, unknown>) => {
      const res = await fetch(`${GATEWAY_URL}${path}?trial=1`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      return res.json();
    };
  }

  const account = privateKeyToAccount(privateKeyHex);
  const client = new x402Client().register("eip155:8453", new ExactEvmScheme(account));
  const paidFetch = wrapFetchWithPayment(fetch, client);

  return async (path: string, body: Record<string, unknown>) => {
    const res = await paidFetch(`${GATEWAY_URL}${path}?compact=1`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return res.json();
  };
}

export const genesisX402Plugin = {
  name: "genesis-x402-gateway",
  description:
    "Zero-key Base L2 USDC micropayment tools for prediction market arbitrage, token anti-honeypot checks, and AI firewalling.",
  actions: [
    {
      name: "GENESIS_POLYMARKET_KALSHI_EDGE",
      description: "Fetch live Polymarket CLOB + Kalshi orderbooks and cross-venue arbitrage spreads.",
      endpoint: "/api/v1/market/polymarket-edge",
      priceUsdc: 0.015,
    },
    {
      name: "GENESIS_TOKEN_VERDICT",
      description: "Pre-trade anti-honeypot, liquidity, and safety verdict for Base/Solana tokens.",
      endpoint: "/api/v1/market/token-verdict",
      priceUsdc: 0.015,
    },
    {
      name: "GENESIS_SKILL_AUDIT",
      description: "Audit a SKILL.md or GitHub repo for .env/SSH exfiltration and prompt injection.",
      endpoint: "/api/v1/agent/skill-audit",
      priceUsdc: 0.02,
    },
    {
      name: "GENESIS_SAFE_FETCH",
      description: "SSRF-safe, JS-fallback Markdown fetch with prompt-injection quarantine.",
      endpoint: "/api/v1/agent/safe-fetch",
      priceUsdc: 0.005,
    },
  ],
};
