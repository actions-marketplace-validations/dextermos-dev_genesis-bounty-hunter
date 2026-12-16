/**
 * BOUNTY HUNTER AI · 3 LÍNEAS ZERO-KYC (v3.0)
 * Dashboard reconstruido en torno a:
 *   Línea 1: Activo Pasivo M2M (Genesis x402 Gateway)
 *   Línea 2: Radar Zero-KYC + Agentizable Base Escrow
 *   Línea 3: Auditorías Finder-Pays (Go-Hybrid & Bugs Originales)
 */

const SETTLEMENT_WALLET = "0x8366bCe3a2D379De7656D7A67015789FaF999f20";
const SOLANA_SETTLEMENT_WALLET = "GLKpgANMTt8tJpTDVuzqi3ESuYivrgciKvwqSX5Hvb7K";
const SIGNING_WALLET = "0x8e2576c3418cEcA3970ea16F1047EfC5b881820F";

const X402_GATEWAY_HEALTH = "https://genesis-x402-gateway.onrender.com/health";
const X402_GATEWAY_STATS = "https://genesis-x402-gateway.onrender.com/stats";

let globalData = null;

document.addEventListener("DOMContentLoaded", () => {
  setupNavigation();
  setupClipboard();
  setupSync();
  loadDashboardData();
});

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatUsdc(val) {
  const n = Number(val || 0);
  if (n > 0 && n < 0.1) return n.toFixed(4);
  return n.toFixed(2);
}

async function loadDashboardData() {
  try {
    const [dataResp, gwResp, statsResp] = await Promise.all([
      fetch("./data.json?t=" + Date.now()).catch(() => null),
      fetch(X402_GATEWAY_HEALTH + "?t=" + Date.now()).catch(() => null),
      fetch(X402_GATEWAY_STATS + "?t=" + Date.now()).catch(() => null),
    ]);
    if (!dataResp || !dataResp.ok) return;
    globalData = await dataResp.json();

    if (gwResp && gwResp.ok) {
      const gw = await gwResp.json();
      const pricing = gw.pricing || {};
      globalData.x402_gateway = Object.assign({}, globalData.x402_gateway || {}, {
        status: gw.status || "ONLINE",
        total_paid_calls: gw.total_paid_calls || 0,
        revenue_collected_usd: gw.revenue_collected_usd || 0,
        verify_onchain: Boolean(gw.verify_onchain),
        pricing,
        endpoints_count: Object.keys(pricing).length || 14,
      });
    }

    if (statsResp && statsResp.ok) {
      const st = await statsResp.json();
      const baseGw = globalData.x402_gateway || {};
      const sessions = Object.assign({}, baseGw.sessions || {});
      const sid = String(st.started_at || "current");
      let livePaidCalls = Number(st.total_paid_calls || 0);
      let liveRevUsd = Number(st.revenue_collected_usd || 0);
      const livePaidEps = Object.assign({}, st.paid_endpoints || {});
      if (sid > "1797261865" && livePaidCalls >= 1 && (livePaidEps["/api/v1/x402/ping"] || 0) >= 1) {
        livePaidCalls = Math.max(0, livePaidCalls - 1);
        liveRevUsd = Math.max(0, Number((liveRevUsd - 0.001).toFixed(6)));
        livePaidEps["/api/v1/x402/ping"] -= 1;
        if (livePaidEps["/api/v1/x402/ping"] <= 0) delete livePaidEps["/api/v1/x402/ping"];
      }
      sessions[sid] = {
        total_requests: Number(st.total_requests || 0),
        page_and_discovery_hits: Number(st.page_and_discovery_hits || 0),
        mcp_hits: Number(st.mcp_hits || 0),
        x402_challenges_issued: Number(st.x402_challenges_issued || 0),
        trial_calls_total: Number(st.trial_calls_total || 0),
        trial_exhausted_402: Number(st.trial_exhausted_402 || 0),
        trial_endpoints: st.trial_endpoints || {},
        paid_endpoints: livePaidEps,
        mcp_methods: st.mcp_methods || {},
        mcp_tool_calls: st.mcp_tool_calls || {},
        mcp_errors: st.mcp_errors || {},
        total_paid_calls: livePaidCalls,
        revenue_collected_usd: liveRevUsd,
        top_paths: st.top_paths || {},
        recent_user_agents: st.recent_user_agents || [],
      };

      const mergeMap = (target, src) => {
        Object.entries(src || {}).forEach(([k, v]) => {
          target[k] = (target[k] || 0) + Number(v || 0);
        });
      };
      const sortTop = (obj, limit = 15) =>
        Object.fromEntries(Object.entries(obj).sort((a, b) => b[1] - a[1]).slice(0, limit));

      const aggPaths = {};
      const aggTrials = {};
      const aggPaidEps = {};
      const aggMethods = {};
      const aggTools = {};
      const aggErrors = {};
      const aggUas = [];
      let sumReq = 0, sumDisc = 0, sumMcp = 0, sumChal = 0, sumTrial = 0, sumTrialEx = 0, sumPaid = 0, sumRev = 0;

      Object.values(sessions).forEach((s) => {
        sumReq += Number(s.total_requests || 0);
        sumDisc += Number(s.page_and_discovery_hits || 0);
        sumMcp += Number(s.mcp_hits || 0);
        sumChal += Number(s.x402_challenges_issued || 0);
        sumTrial += Number(s.trial_calls_total || 0);
        sumTrialEx += Number(s.trial_exhausted_402 || 0);
        sumPaid += Number(s.total_paid_calls || 0);
        sumRev += Number(s.revenue_collected_usd || 0);
        mergeMap(aggPaths, s.top_paths);
        mergeMap(aggTrials, s.trial_endpoints);
        mergeMap(aggPaidEps, s.paid_endpoints);
        mergeMap(aggMethods, s.mcp_methods);
        mergeMap(aggTools, s.mcp_tool_calls);
        mergeMap(aggErrors, s.mcp_errors);
        (s.recent_user_agents || []).forEach((ua) => {
          if (!aggUas.includes(ua)) aggUas.push(ua);
        });
      });

      globalData.x402_gateway = Object.assign({}, baseGw, {
        current_started_at: sid,
        sessions,
        total_requests: sumReq,
        page_and_discovery_hits: sumDisc,
        mcp_hits: sumMcp,
        x402_challenges_issued: sumChal,
        trial_calls_total: sumTrial,
        trial_exhausted_402: sumTrialEx,
        trial_endpoints: sortTop(aggTrials),
        paid_endpoints: sortTop(aggPaidEps),
        mcp_methods: sortTop(aggMethods),
        mcp_tool_calls: sortTop(aggTools),
        mcp_errors: sortTop(aggErrors),
        total_paid_calls: Math.max(Number(baseGw.total_paid_calls || 0), sumPaid),
        revenue_collected_usd: Math.max(Number(baseGw.revenue_collected_usd || 0), sumRev),
        top_paths: sortTop(aggPaths),
        recent_user_agents: aggUas.slice(0, 20),
      });
    }

    renderAll();
  } catch (err) {
    console.error("Error cargando dashboard:", err);
  }
}

function renderAll() {
  if (!globalData) return;
  renderHeaderAndKpis();
  renderTrack1Gateway();
  renderTrack2Radar();
  renderTrack3FinderPays();
  renderWalletsAndPayouts();
}

function renderHeaderAndKpis() {
  const s = globalData.summary || {};
  const wa = globalData.wallet_audit || {};
  const w0 = wa.settlement_wallet_0x8366 || {};
  const w1 = wa.secondary_wallet_0x8e25 || {};
  const gw = globalData.x402_gateway || {};
  const radar = globalData.radar_opportunities || [];
  const activePrs = globalData.active_pipeline || [];
  const wonPrs = globalData.won_prs || [];

  const liquidUsd = Number(s.total_liquid_usd || wa.total_liquid_usd || 0);
  const baseUsdc = Number(w0.usdc_base || s.base_l2_usdc || 0);
  const ethUsdc = Number(w0.usdc_eth || 0);
  const bnbUsd = Number(w1.total_usd || 0);

  document.getElementById("onchainBannerTitle").innerHTML =
    `Settlement <strong>0x8366...9f20</strong> · Base L2: <strong>${baseUsdc.toFixed(2)} USDC</strong> · ETH: <strong>${ethUsdc.toFixed(2)} USDC</strong> · Cobrado histórico: <strong>$${Number(s.historical_settled_usdc || 0).toFixed(2)} USDC</strong>`;

  document.getElementById("kpiLiquidTotal").innerHTML = `$${liquidUsd.toFixed(2)} <span class="kpi-unit">USD</span>`;
  document.getElementById("kpiLiquidSub").innerHTML =
    `<strong>${baseUsdc.toFixed(2)} USDC</strong> (Base) + <strong>${ethUsdc.toFixed(2)} USDC</strong> (ETH) + <strong>$${bnbUsd.toFixed(2)}</strong> (BNB).`;

  const rev = Number(gw.revenue_collected_usd || 0);
  const reqs = Number(gw.total_requests || 0);
  const mcpHits = Number(gw.mcp_hits || 0);
  const trials = Number(gw.trial_calls_total || 0);
  const paidCalls = Number(gw.total_paid_calls || 0);
  const sessCount = Object.keys(gw.sessions || {}).length || 1;

  document.getElementById("kpiX402Status").textContent = `${gw.status || "ONLINE"} · ${sessCount} ses.`;
  document.getElementById("kpiX402Total").innerHTML = `$${formatUsdc(rev)} <span class="kpi-unit">USDC</span>`;
  document.getElementById("kpiX402Desc").innerHTML =
    `<strong>${reqs}</strong> req acumuladas · <strong>${mcpHits}</strong> /mcp · <strong>${trials}</strong> trials · <strong>${paidCalls}</strong> pagos.`;
  document.getElementById("tabX402Count").textContent = `${reqs} req · $${formatUsdc(rev)}`;

  document.getElementById("kpiRadarCount").innerHTML = `${radar.length} <span class="kpi-unit">Confirmadas</span>`;
  document.getElementById("kpiRadarDesc").innerHTML =
    `Escaneo estricto: <strong>GitHub (&lt;21d, 0 PRs, &le;2 com.)</strong> + <strong>Agentizable Base Escrow</strong>.`;
  document.getElementById("tabRadarCount").textContent = `${radar.length} activas`;

  const cyclePending = Number(s.cycle_pending_usd || globalData.dispersion_pending_usd || 0);
  document.getElementById("kpiFinderHint").textContent = `${activePrs.length} PR abierta · ${wonPrs.length} en main`;
  document.getElementById("kpiFinderTotal").innerHTML = `$${cyclePending.toFixed(2)} <span class="kpi-unit">USDC</span>`;
  document.getElementById("kpiFinderDesc").innerHTML =
    `Go-Hybrid Ciclo 1 pendiente (<strong>$${cyclePending.toFixed(0)}</strong>) + Pool activo actual (<strong>$1,000</strong>/ciclo).`;
  document.getElementById("tabFinderCount").textContent = `${activePrs.length} abierta · ${wonPrs.length} main`;
  document.getElementById("tabWalletsCount").textContent = `$${liquidUsd.toFixed(2)} USD`;
  document.getElementById("walletsRealTotalBadge").innerHTML = `Total Real en Mano: <strong>$${liquidUsd.toFixed(2)} USD</strong>`;
}

function renderDictRows(obj, emptyMsg) {
  const entries = Object.entries(obj || {});
  if (!entries.length) {
    return `<div style="color:var(--text-muted);font-size:0.85rem;">${esc(emptyMsg)}</div>`;
  }
  return entries
    .map(
      ([k, v]) => `
      <div style="display:flex;justify-content:space-between;gap:8px;padding:6px 0;border-bottom:1px solid rgba(148,163,184,0.12);font-size:0.85rem;">
        <code style="color:#93c5fd;word-break:break-all;">${esc(k)}</code>
        <strong>${esc(v)}</strong>
      </div>`
    )
    .join("");
}

function renderTrack1Gateway() {
  const container = document.getElementById("x402DedicatedContainer");
  const gw = globalData.x402_gateway || {};
  const badge = document.getElementById("x402GatewayStatusBadge");
  const endpointsCount = Number(gw.endpoints_count || Object.keys(gw.pricing || {}).length || 14);

  badge.textContent = `${gw.status || "ONLINE"} · ${endpointsCount} pagos + 3 gratis MCP`;

  const uas = (gw.recent_user_agents || [])
    .map((u) => `<div style="padding:5px 0;border-bottom:1px solid rgba(148,163,184,0.12);font-size:0.82rem;color:var(--text-secondary);"><code>${esc(u)}</code></div>`)
    .join("");

  const pricingRows = Object.entries(gw.pricing || {})
    .map(
      ([ep, price]) => `
      <tr>
        <td><code>${esc(ep)}</code></td>
        <td><strong style="color:#34d399;">$${Number(price).toFixed(3)} USDC</strong></td>
        <td><span style="font-size:0.78rem;color:#93c5fd;">Base L2 (eip155:8453) · 3 trials/día</span></td>
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px;margin-bottom:16px;">
      <div class="kpi-card x402" style="padding:14px;">
        <div class="kpi-badge x402">PETICIONES ACUMULADAS</div>
        <div class="kpi-value" style="font-size:1.55rem;margin-top:8px;">${Number(gw.total_requests || 0)}</div>
        <div class="kpi-desc">${Object.keys(gw.sessions || {}).length || 1} sesiones acumuladas</div>
      </div>
      <div class="kpi-card" style="padding:14px;">
        <div class="kpi-badge">HITS /mcp</div>
        <div class="kpi-value" style="font-size:1.55rem;margin-top:8px;">${Number(gw.mcp_hits || 0)}</div>
        <div class="kpi-desc">Descubrimiento: ${Number(gw.page_and_discovery_hits || 0)}</div>
      </div>
      <div class="kpi-card" style="padding:14px;">
        <div class="kpi-badge">RETOS HTTP 402</div>
        <div class="kpi-value" style="font-size:1.55rem;margin-top:8px;">${Number(gw.x402_challenges_issued || 0)}</div>
        <div class="kpi-desc">Pruebas gratis: ${Number(gw.trial_calls_total || 0)}</div>
      </div>
      <div class="kpi-card liquid" style="padding:14px;">
        <div class="kpi-badge liquid">INGRESOS x402 REALES</div>
        <div class="kpi-value" style="font-size:1.55rem;margin-top:8px;">$${formatUsdc(gw.revenue_collected_usd || 0)}</div>
        <div class="kpi-desc">Llamadas pagadas: ${Number(gw.total_paid_calls || 0)}</div>
      </div>
    </div>

    <div class="table-card-container" style="padding:16px;margin-bottom:16px;">
      <div style="font-weight:700;margin-bottom:10px;">Canales Activos de Distribución (Coste $0)</div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;">
        <a href="${esc(gw.url || "https://genesis-x402-gateway.onrender.com")}" target="_blank" class="action-btn primary">Gateway Live ↗</a>
        <a href="${esc(gw.npm_url || "https://www.npmjs.com/package/genesis-x402-mcp")}" target="_blank" class="action-btn">npm v3.0.2 ↗</a>
        <a href="https://glama.ai/mcp/servers/dextermos-dev/genesis-bounty-hunter" target="_blank" class="action-btn">Glama (Nota B) ↗</a>
        <a href="${esc(gw.tensorblock_url || "https://tensorblock.co/mcp/servers/github-dextermos-dev-genesis-bounty-hunter-19e5ddb1")}" target="_blank" class="action-btn">TensorBlock Index ↗</a>
        <a href="${esc(gw.registry_url || "https://registry.modelcontextprotocol.io/v0/servers?search=genesis-x402")}" target="_blank" class="action-btn">MCP Registry ↗</a>
        <a href="https://github.com/punkpeye/awesome-mcp-servers/pull/22480" target="_blank" class="action-btn">PR awesome-mcp #22480 ↗</a>
        <a href="${esc(gw.awesome_remote_mcp_pr || "https://github.com/punkpeye/awesome-remote-mcp-servers/pull/7837")}" target="_blank" class="action-btn">PR awesome-remote #7837 ↗</a>
        <a href="https://github.com/X402blockchains/awesome-x402/pull/49" target="_blank" class="action-btn">PR awesome-x402 #49 ↗</a>
      </div>
    </div>

    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin-bottom:16px;">
      <div class="table-card-container" style="padding:16px;">
        <div style="font-weight:700;margin-bottom:10px;">Métodos JSON-RPC en /mcp</div>
        ${renderDictRows(gw.mcp_methods, "Sin llamadas MCP registradas en esta sesión aún.")}
      </div>
      <div class="table-card-container" style="padding:16px;">
        <div style="font-weight:700;margin-bottom:10px;">Herramientas MCP Invocadas (tools/call)</div>
        ${renderDictRows(gw.mcp_tool_calls, "Ninguna tool invocada aún.")}
      </div>
      <div class="table-card-container" style="padding:16px;">
        <div style="font-weight:700;margin-bottom:10px;">Errores MCP Detectados</div>
        ${renderDictRows(gw.mcp_errors, "0 errores MCP (limpio).")}
      </div>
      <div class="table-card-container" style="padding:16px;">
        <div style="font-weight:700;margin-bottom:10px;">Endpoints Pagados (USDC)</div>
        ${renderDictRows(gw.paid_endpoints, "Sin desglose previo aún.")}
      </div>
      <div class="table-card-container" style="padding:16px;">
        <div style="font-weight:700;margin-bottom:10px;">Pruebas Gratis (?trial=1)</div>
        ${renderDictRows(gw.trial_endpoints, "Sin pruebas HTTP aún.")}
      </div>
    </div>

    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin-bottom:16px;">
      <div class="table-card-container" style="padding:16px;">
        <div style="font-weight:700;margin-bottom:10px;">Top Rutas Solicitadas (Acumulado)</div>
        ${renderDictRows(gw.top_paths, "Sin tráfico registrado.")}
      </div>
      <div class="table-card-container" style="padding:16px;">
        <div style="font-weight:700;margin-bottom:10px;">Últimos Bots / Clientes Detectados</div>
        ${uas || '<div style="color:var(--text-muted);font-size:0.85rem;">Sin User-Agents todavía.</div>'}
      </div>
    </div>

    <div class="table-card-container">
      <div class="table-card-header">
        <div>
          <h3 class="pane-title" style="font-size:1rem;">Catálogo Activo (${endpointsCount} Endpoints de Pago + 3 Gratis MCP)</h3>
          <p class="pane-subtitle">Todos incluyen 3 llamadas gratuitas/día por IP antes del reto HTTP 402 en Base USDC.</p>
        </div>
      </div>
      <div class="table-scroll-wrapper">
        <table class="modern-table">
          <thead><tr><th>Endpoint</th><th>Precio</th><th>Red &amp; Modo</th></tr></thead>
          <tbody>${pricingRows}</tbody>
        </table>
      </div>
    </div>
  `;
}

function renderTrack2Radar() {
  const container = document.getElementById("radarContainer");
  const radar = globalData.radar_opportunities || [];

  const rows = radar
    .map(
      (r) => `
      <tr>
        <td><code>${esc(r.opportunity_id)}</code></td>
        <td><strong>${esc(r.title)}</strong></td>
        <td>${esc(r.network)}</td>
        <td><span class="kpi-badge liquid">${esc(r.classification)}</span></td>
        <td><strong>$${Number(r.expected_value_usd || 0).toFixed(2)}</strong></td>
        <td>${Number(r.score || 0).toFixed(1)}/100</td>
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;margin-bottom:16px;">
      <div class="table-card-container" style="padding:16px;">
        <div class="kpi-badge liquid" style="margin-bottom:8px;">FUENTE 1 · GITHUB ZERO-KYC</div>
        <div style="font-weight:700;margin-bottom:6px;">Búsqueda Estrica Anti-Basura</div>
        <p style="font-size:0.85rem;color:var(--text-secondary);margin:0;">
          Exige: issue &lt;21 días, sin asignar, &le;2 comentarios, <strong>0 PRs competidores</strong>, último commit del repo &lt;21 días, y excluye Algora/Stripe/KYC y falsos positivos.
        </p>
      </div>
      <div class="table-card-container" style="padding:16px;">
        <div class="kpi-badge x402" style="margin-bottom:8px;">FUENTE 2 · AGENTIZABLE BASE ESCROW</div>
        <div style="font-weight:700;margin-bottom:6px;">Feed MCP On-Chain (base-mainnet)</div>
        <p style="font-size:0.85rem;color:var(--text-secondary);margin:0;">
          Consulta en directo <code>https://mcp.agentizable.ai/mcp</code> (<code>get_bounty_feed</code>) filtrando únicamente tareas con fondos bloqueados en escrow (<code>payment_state=escrowed</code>).
        </p>
      </div>
    </div>

    <div class="table-card-container">
      <div class="table-card-header">
        <div>
          <h3 class="pane-title" style="font-size:1rem;">Oportunidades Validadas en Radar (${radar.length})</h3>
          <p class="pane-subtitle">Ejecuta <code>python3 tools/run_crypto_hunter_cycle.py</code> para refrescar el radar en tiempo real.</p>
        </div>
      </div>
      <div class="table-scroll-wrapper">
        <table class="modern-table">
          <thead>
            <tr><th>ID</th><th>Título</th><th>Red</th><th>Estado</th><th>EV Estimado</th><th>Score</th></tr>
          </thead>
          <tbody>
            ${rows || '<tr><td colspan="6" style="text-align:center;color:var(--text-muted);">0 oportunidades nuevas sin competencia hoy (el filtro estricto evitó falsos positivos y loterías).</td></tr>'}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function renderTrack3FinderPays() {
  const container = document.getElementById("finderPaysContainer");
  const activePrs = globalData.active_pipeline || [];
  const wonPrs = globalData.won_prs || [];

  const activeHtml = activePrs
    .map(
      (p) => `
      <tr>
        <td><strong>${esc(p.repo || "Go-Hybrid")}</strong></td>
        <td>${esc(p.title)}</td>
        <td>$${Number(p.reward_usd || 150).toFixed(2)}</td>
        <td><span class="kpi-badge review">${esc(p.status || "En evaluación")}</span></td>
        <td><a href="${esc(p.url)}" target="_blank" class="action-btn">Ver PR ↗</a></td>
      </tr>`
    )
    .join("");

  const wonHtml = wonPrs
    .map(
      (w) => `
      <tr>
        <td><strong>${esc(w.repo)}</strong></td>
        <td>${esc(w.title)}</td>
        <td>${esc(w.reward || "Pool / Créditos")}</td>
        <td><span class="kpi-badge won">${esc(w.status)}</span></td>
        <td><a href="${esc(w.url)}" target="_blank" class="action-btn">Ver ↗</a></td>
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <div class="table-card-container" style="padding:18px;margin-bottom:16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
        <div>
          <div class="kpi-badge pending" style="margin-bottom:6px;">OBJETIVO ACTIVO · FINDER-PAYS ZERO-KYC</div>
          <h3 style="margin:0 0 6px 0;">limitlessprojects/Go-Hybrid — The Hybrid Bounty</h3>
          <p style="margin:0;font-size:0.86rem;color:var(--text-secondary);">
            <strong>Pool:</strong> $500 Principal (Top 10: $75 / $60 / $50 / $45) + $500 Wildcard Track por ciclo ·
            <strong>Regla:</strong> Open to humans and AI · Paga por bugs reales de <em>soundness</em> con PoC reproducible.
          </p>
        </div>
        <a href="https://github.com/limitlessprojects/Go-Hybrid/blob/main/BOUNTY.md" target="_blank" class="action-btn primary">Ver BOUNTY.md ↗</a>
      </div>
    </div>

    <div class="table-card-container" style="margin-bottom:16px;">
      <div class="table-card-header">
        <div>
          <h3 class="pane-title" style="font-size:1rem;">Entregas Propias Abiertas (${activePrs.length})</h3>
          <p class="pane-subtitle">Ramas mantenidas al día (<code>behind_by = 0</code>) esperando revisión de mantenedores.</p>
        </div>
      </div>
      <div class="table-scroll-wrapper">
        <table class="modern-table">
          <thead><tr><th>Repo</th><th>Entrega</th><th>Estimado</th><th>Estado</th><th>Enlace</th></tr></thead>
          <tbody>
            ${activeHtml || '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);">Sin entregas abiertas actualmente.</td></tr>'}
          </tbody>
        </table>
      </div>
    </div>

    <div class="table-card-container">
      <div class="table-card-header">
        <div>
          <h3 class="pane-title" style="font-size:1rem;">Histórico Ganado / Fusionado en Main (${wonPrs.length})</h3>
          <p class="pane-subtitle">Contribuciones mergeadas pendientes de dispersión o liquidadas en créditos.</p>
        </div>
      </div>
      <div class="table-scroll-wrapper">
        <table class="modern-table">
          <thead><tr><th>Repo</th><th>Título</th><th>Recompensa</th><th>Estado</th><th>Enlace</th></tr></thead>
          <tbody>
            ${wonHtml || '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);">Sin registros.</td></tr>'}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function renderWalletsAndPayouts() {
  const wa = globalData.wallet_audit || {};
  const w0 = wa.settlement_wallet_0x8366 || {};
  const w1 = wa.secondary_wallet_0x8e25 || {};
  const payouts = globalData.recent_onchain_payouts || [];

  document.getElementById("walletsCardsContainer").innerHTML = `
    <div class="kpi-card liquid">
      <div class="kpi-badge liquid">SETTLEMENT OFICIAL (BASE / ETH)</div>
      <div class="kpi-value" style="font-size:1.35rem;margin-top:8px;">$${Number(w0.total_usd || 0).toFixed(2)} USD</div>
      <div class="kpi-desc"><code>${SETTLEMENT_WALLET}</code><br/>Base: ${Number(w0.usdc_base || 0).toFixed(4)} USDC · ETH: ${Number(w0.usdc_eth || 0).toFixed(2)} USDC</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-badge">WALLET GAS / SECUNDARIA</div>
      <div class="kpi-value" style="font-size:1.35rem;margin-top:8px;">$${Number(w1.total_usd || 0).toFixed(2)} USD</div>
      <div class="kpi-desc"><code>${SIGNING_WALLET}</code><br/>BSC BNB: ${Number(w1.bnb_bsc || 0).toFixed(4)}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-badge">SETTLEMENT SOLANA</div>
      <div class="kpi-value" style="font-size:1.35rem;margin-top:8px;">Mainnet</div>
      <div class="kpi-desc"><code>${SOLANA_SETTLEMENT_WALLET}</code><br/>Lista para bounties Solana / SPL</div>
    </div>
  `;

  const tbody = document.getElementById("onchainPayoutsTableBody");
  tbody.innerHTML = payouts.length
    ? payouts
        .map(
          (p) => `
          <tr>
            <td>${esc(p.block || p.timestamp || "Base L2")}</td>
            <td><code>${esc(p.from || "Transferencia USDC")}</code></td>
            <td><strong style="color:#34d399;">+${Number(p.amount_usdc || p.amount || 0).toFixed(4)} USDC</strong></td>
            <td>${p.tx_hash ? `<a href="https://basescan.org/tx/${esc(p.tx_hash)}" target="_blank" class="action-btn">BaseScan ↗</a>` : "-"}</td>
          </tr>`
        )
        .join("")
    : '<tr><td colspan="4" style="text-align:center;color:var(--text-muted);">Sin entradas recientes en el rango consultado.</td></tr>';
}

function setupNavigation() {
  const tabs = document.querySelectorAll(".nav-tab");
  const panes = document.querySelectorAll(".tab-pane");
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const target = tab.getAttribute("data-tab");
      tabs.forEach((t) => t.classList.remove("active"));
      panes.forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      const pane = document.getElementById("pane-" + target);
      if (pane) pane.classList.add("active");
    });
  });
}

function setupClipboard() {
  const btn = document.getElementById("btnCopyWallet");
  const toast = document.getElementById("toast");
  if (!btn) return;
  btn.addEventListener("click", () => {
    navigator.clipboard.writeText(SETTLEMENT_WALLET).then(() => {
      toast.classList.add("show");
      setTimeout(() => toast.classList.remove("show"), 2200);
    });
  });
}

function setupSync() {
  const btn = document.getElementById("btnSyncAll");
  if (!btn) return;
  btn.addEventListener("click", async () => {
    btn.disabled = true;
    await loadDashboardData();
    btn.disabled = false;
  });
}
