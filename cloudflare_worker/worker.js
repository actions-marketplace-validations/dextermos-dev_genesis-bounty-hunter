const ORIGIN = "https://genesis-x402-gateway.onrender.com";
const EDGE_TTL_SECONDS = 3600;
const MCP_DISCOVERY_METHODS = new Set([
  "initialize",
  "tools/list",
  "resources/list",
  "resources/templates/list",
  "prompts/list",
  "server/discover",
]);

const PAYMENT_HEADERS = [
  "payment-signature",
  "x-payment",
  "x-payment-proof",
  "authorization",
  "x-genesis-key",
  "x-nano-payment",
  "x-solana-payment",
  "x-api-key",
  "x-origin-key",
  "x-x402layer-key",
];

function isBypassRequest(request, url) {
  if (request.method !== "GET" && request.method !== "HEAD") return true;
  if (url.search && url.search.length > 0) return true;
  if (url.pathname === "/stats" || url.pathname.startsWith("/checkout")) return true;
  for (const h of PAYMENT_HEADERS) {
    if (request.headers.has(h)) return true;
  }
  return false;
}

function isEdgeCacheablePath(pathname) {
  return (
    pathname === "/health" ||
    pathname === "/api/status" ||
    pathname === "/llms.txt" ||
    pathname === "/openapi.json" ||
    pathname === "/n8n-template.json" ||
    pathname === "/robots.txt" ||
    pathname === "/sitemap.xml" ||
    pathname === "/favicon.ico" ||
    pathname.startsWith("/.well-known/") ||
    pathname.startsWith("/api/v1/")
  );
}

function rewriteOriginInBody(buf, headers, targetOrigin) {
  const ct = (headers.get("content-type") || "").toLowerCase();
  if (
    ct.includes("application/json") ||
    ct.includes("text/plain") ||
    ct.includes("text/markdown") ||
    ct.includes("text/html")
  ) {
    const text = new TextDecoder().decode(buf);
    if (text.includes(ORIGIN)) {
      return new TextEncoder().encode(text.split(ORIGIN).join(targetOrigin));
    }
  }
  return buf;
}

function rewritePaymentRequiredHeader(val, targetOrigin) {
  if (!val) return val;
  try {
    const bin = atob(val);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const text = new TextDecoder().decode(bytes);
    if (!text.includes(ORIGIN)) return val;
    const updated = text.split(ORIGIN).join(targetOrigin);
    const outBytes = new TextEncoder().encode(updated);
    let outBin = "";
    for (let i = 0; i < outBytes.length; i++) outBin += String.fromCharCode(outBytes[i]);
    return btoa(outBin);
  } catch {
    return val;
  }
}

function buildRewrittenHeaders(origHeaders, targetOrigin, originalStatus) {
  const h = new Headers(origHeaders);
  h.delete("cache-control");
  h.set("X-Genesis-Edge", "cloudflare-worker");
  h.set("Access-Control-Expose-Headers", "PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-Payment-Required");
  const pr = h.get("payment-required");
  if (pr) {
    h.set("PAYMENT-REQUIRED", rewritePaymentRequiredHeader(pr, targetOrigin));
  }
  if (originalStatus === 402) {
    h.set("Cache-Control", "no-store");
  }
  return h;
}

async function handleMcpDiscoveryEdge(request, url, ctx) {
  const rawBody = await request.text();
  let rpc;
  try {
    rpc = JSON.parse(rawBody);
  } catch {
    rpc = null;
  }
  if (!rpc || Array.isArray(rpc) || !MCP_DISCOVERY_METHODS.has(rpc.method)) {
    const upstreamReq = new Request(new URL(url.pathname + url.search, ORIGIN).toString(), {
      method: request.method,
      headers: request.headers,
      body: rawBody,
      redirect: "manual",
    });
    return fetch(upstreamReq);
  }

  const cache = caches.default;
  const cacheKey = new Request(`${ORIGIN}/__mcp_edge_v2__/${encodeURIComponent(rpc.method)}`, {
    method: "GET",
  });
  const cached = await cache.match(cacheKey);
  if (cached) {
    const cachedJson = await cached.json();
    cachedJson.id = rpc.id ?? null;
    const h = buildRewrittenHeaders(cached.headers, url.origin, 200);
    h.delete("content-length");
    h.set("X-Edge-Cache", "HIT");
    return new Response(JSON.stringify(cachedJson), { status: 200, headers: h });
  }

  const upstreamResp = await fetch(new URL(url.pathname + url.search, ORIGIN).toString(), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: rawBody,
  });
  const rawBuf = await upstreamResp.arrayBuffer();
  const bodyBuf = rewriteOriginInBody(rawBuf, upstreamResp.headers, url.origin);
  if (upstreamResp.status === 200) {
    const storeHeaders = new Headers(upstreamResp.headers);
    storeHeaders.delete("content-length");
    storeHeaders.set("Cache-Control", `public, max-age=${EDGE_TTL_SECONDS}`);
    ctx.waitUntil(cache.put(cacheKey, new Response(bodyBuf, { status: 200, headers: storeHeaders })));
  }
  const outHeaders = buildRewrittenHeaders(upstreamResp.headers, url.origin, upstreamResp.status);
  outHeaders.delete("content-length");
  outHeaders.set("X-Edge-Cache", "MISS");
  return new Response(bodyBuf, { status: upstreamResp.status, headers: outHeaders });
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (request.method === "POST" && url.pathname === "/mcp") {
      return handleMcpDiscoveryEdge(request, url, ctx);
    }

    const targetUrl = new URL(url.pathname + url.search, ORIGIN);

    if (isBypassRequest(request, url) || !isEdgeCacheablePath(url.pathname)) {
      const upstreamReq = new Request(targetUrl.toString(), {
        method: request.method,
        headers: request.headers,
        body: request.method === "GET" || request.method === "HEAD" ? undefined : request.body,
        redirect: "manual",
      });
      const upstreamResp = await fetch(upstreamReq);
      const rawBuf = await upstreamResp.arrayBuffer();
      const bodyBuf = rewriteOriginInBody(rawBuf, upstreamResp.headers, url.origin);
      const outHeaders = buildRewrittenHeaders(upstreamResp.headers, url.origin, upstreamResp.status);
      outHeaders.delete("content-length");
      outHeaders.set("X-Edge-Cache", "BYPASS");
      return new Response(bodyBuf, {
        status: upstreamResp.status,
        headers: outHeaders,
      });
    }

    const cache = caches.default;
    const isJsonAccept = (request.headers.get("accept") || "").toLowerCase().includes("application/json");
    const cacheVariant = url.pathname === "/" && isJsonAccept ? "__json__" : "";
    const cacheKey = new Request(
      `${ORIGIN}/__edge_cache_v4__${cacheVariant}${url.pathname}`,
      { method: "GET" }
    );

    const cached = await cache.match(cacheKey);
    if (cached) {
      const origStatus = Number(cached.headers.get("X-Orig-Status") || "200");
      const outHeaders = buildRewrittenHeaders(cached.headers, url.origin, origStatus);
      outHeaders.delete("X-Orig-Status");
      outHeaders.set("X-Edge-Cache", "HIT");
      return new Response(cached.body, {
        status: origStatus,
        headers: outHeaders,
      });
    }

    const upstreamResp = await fetch(targetUrl.toString(), {
      method: request.method,
      headers: request.headers,
      redirect: "manual",
    });

    const rawBuf = await upstreamResp.arrayBuffer();
    const bodyBuf = rewriteOriginInBody(rawBuf, upstreamResp.headers, url.origin);
    if (upstreamResp.status === 200 || upstreamResp.status === 402) {
      const storeHeaders = new Headers(upstreamResp.headers);
      storeHeaders.delete("content-length");
      storeHeaders.set("X-Orig-Status", String(upstreamResp.status));
      storeHeaders.set("Cache-Control", `public, max-age=${EDGE_TTL_SECONDS}`);
      const toCache = new Response(bodyBuf, {
        status: 200,
        headers: storeHeaders,
      });
      ctx.waitUntil(cache.put(cacheKey, toCache));
    }

    const outHeaders = buildRewrittenHeaders(upstreamResp.headers, url.origin, upstreamResp.status);
    outHeaders.delete("content-length");
    outHeaders.set("X-Edge-Cache", "MISS");
    return new Response(bodyBuf, {
      status: upstreamResp.status,
      headers: outHeaders,
    });
  },
};
