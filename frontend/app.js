const usd = (v) => v == null ? "–" : "$" + Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 }).format(v);
const num = (v) => v == null ? "–" : Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 }).format(v);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const row = (cells) => { const tr = el("tr"); cells.forEach(([t, cls]) => tr.appendChild(el("td", cls, t))); return tr; };
const get = (p) => fetch(p, { headers: { accept: "application/json" } }).then((r) => { if (!r.ok) throw new Error(p + " " + r.status); return r.json(); });

async function load() {
  const [summary, positions, liquidity, stable, alerts] = await Promise.all(
    ["/api/summary", "/api/positions", "/api/liquidity", "/api/stablecoin", "/api/alerts"].map(get));

  document.getElementById("env").textContent = summary.env;
  const kpis = document.getElementById("kpis");
  kpis.replaceChildren(...[
    ["Total cash (USD eq.)", usd(summary.total_usd)],
    ["Currencies", summary.currencies],
    ["USDL supply", usd(summary.usdl_supply)],
    ["USDL reserve ratio", summary.usdl_reserve_ratio ? (summary.usdl_reserve_ratio * 100).toFixed(2) + "%" : "–"],
    ["Open alerts", `${summary.open_alerts} (${summary.high_alerts} high)`],
  ].map(([label, value]) => { const d = el("div", "kpi"); d.append(el("b", null, String(value)), el("span", null, label)); return d; }));

  const al = document.getElementById("alerts");
  al.replaceChildren(...(alerts.length ? alerts.map((a) => el("li", a.severity, `${a.area}: ${a.message}`)) : [el("li", "ok", "No open alerts")]));

  document.getElementById("liq").replaceChildren(...liquidity.map((r) => row([
    [r.currency], [num(r.balance), "num"], [num(r.avg_net_outflow_per_day), "num"],
    [r.runway_days == null ? "no net outflow" : r.runway_days, "num"], [r.status, r.status]])));

  document.getElementById("acct").replaceChildren(...positions.accounts.map((a) => row([
    [a.name], [a.kind], [a.currency], [num(a.balance), "num"], [usd(a.balance_usd), "num"]])));

  const h = stable.history;
  if (h.length) {
    const ratios = h.map((x) => x.reserve_ratio);
    const lo = Math.min(0.98, ...ratios), hi = Math.max(1.03, ...ratios);
    const y = (v) => 80 - ((v - lo) / (hi - lo)) * 76 - 2;
    const svg = document.getElementById("spark");
    const ns = "http://www.w3.org/2000/svg";
    const line = document.createElementNS(ns, "line");
    line.setAttribute("x1", 0); line.setAttribute("x2", 300); line.setAttribute("y1", y(1)); line.setAttribute("y2", y(1));
    const pl = document.createElementNS(ns, "polyline");
    pl.setAttribute("points", ratios.map((v, i) => `${(i / (ratios.length - 1)) * 300},${y(v)}`).join(" "));
    svg.replaceChildren(line, pl);
    const l = stable.latest;
    const dl = document.getElementById("reserve");
    dl.replaceChildren(...[["Reserve ratio", (l.reserve_ratio * 100).toFixed(2) + "% (dashed line = 100%)"],
      ["Cash share of reserves", (l.cash_share * 100).toFixed(1) + "%"],
      ["Last attestation", `${l.last_attestation} (${l.attestation_age_days} days ago)`]]
      .flatMap(([k, v]) => [el("dt", null, k), el("dd", null, v)]));
  }
}

load().catch((e) => { document.getElementById("alerts").replaceChildren(el("li", "high", "Could not load data: " + e.message)); });
setInterval(() => load().catch(() => {}), 60000);
