"use strict";
// Static results viewer. Reads data.json (built by demo/build_data.py); no network calls beyond it.

const KIND_TEXT = {
  after_cutoff: ["After the cutoff", "Reported (or effective) after the request's as_of date, so it could not be known when deciding."],
  superseded: ["Superseded", "An older row of the same standing; a later authoritative row for the same delivery replaced it."],
  provisional: ["Provisional", "A provisional row or limit, set aside because an authoritative or current one was visible."],
  planning: ["Planning", "A row whose measurement definition is a planning figure, not a measured result."],
  other: ["Other", "Left out for another reason, given in the row."],
};
const OBJECTIVE_TEXT = {
  cost_per_outcome: "lowest cost per outcome",
  max_confirmed_outcomes: "most confirmed outcomes",
  net_value: "highest net value",
};

let DATA = null;
let selected = null;

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function usd(x) {
  if (x === null || x === undefined) return "–";
  const n = Number(x);
  return "$" + (Number.isInteger(n) ? n.toLocaleString("en-US") : n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
}
function num(x, d = 2) {
  if (x === null || x === undefined) return "–";
  const n = Number(x);
  return Number.isInteger(n) ? String(n) : n.toFixed(d);
}
function statusTag(s) {
  const cls = s === "confirmed" ? "good" : s === "pending" ? "warn" : "bad";
  return `<span class="tag ${cls}">${esc(s ?? "n/a")}</span>`;
}
function primaryText(c, m) {
  if (m.primary === null || m.primary === undefined) return "–";
  return c.objective === "max_confirmed_outcomes" ? num(m.primary) + " outcomes" : usd(m.primary);
}

function metricsTable(c, rows) {
  const head = `<tr><th>Ad</th><th>Market</th><th class="num">Spend so far</th><th class="num">Confirmed outcomes</th>
    <th class="num">Primary (${esc(c.objective)})</th><th class="num">${esc(c.secondary.metric)}</th>${rows.some((r) => r.usd !== undefined) ? '<th class="num">Allocation</th>' : ""}</tr>`;
  const body = rows.map((r) => {
    const m = r.metrics || {};
    return `<tr><td>${esc(r.ad)}</td><td>${esc(r.scope)}<span class="sub muted small"> ${esc(r.label)}</span></td>
      <td class="num">${usd(m.spend_usd)}</td><td class="num">${num(m.outcomes, 0)}</td>
      <td class="num">${primaryText(c, m)} ${statusTag(m.primary_status)}</td>
      <td class="num">${m.secondary_pct === null || m.secondary_pct === undefined ? "–" : num(m.secondary_pct) + "%"} ${statusTag(m.secondary_status)}</td>
      ${r.usd !== undefined ? `<td class="num"><strong>${usd(r.usd)}</strong></td>` : ""}</tr>`;
  }).join("");
  return `<div class="table-wrap"><table>${head}${body}</table></div>`;
}

function rejectedPanel(c) {
  const groups = { after_cutoff: [], superseded: [], provisional: [], planning: [], other: [] };
  c.rejected.forEach((r) => (groups[r.kind] || groups.other).push(r));
  const blocks = Object.keys(groups).filter((k) => k !== "other" || groups.other.length).map((k) => {
    const [title, text] = KIND_TEXT[k];
    const items = groups[k].map((r) => `<li><code>${esc(r.id)}</code> (${esc(r.type)}${r.ad ? `, ${esc(r.ad)} in ${esc(r.scope)}` : ""}): <span class="reason">${esc(r.reason)}</span></li>`).join("");
    return `<div class="kind"><h4>${title} <span class="tag">${groups[k].length}</span></h4><p class="small muted">${text}</p>
      ${items ? `<ul>${items}</ul>` : '<p class="empty small">None in this case.</p>'}</div>`;
  }).join("");
  return `<div class="card"><h3>Rejected evidence</h3>
    <p class="small muted">Reports and ad limits the planner saw but did not use, and why. Rejected rows never count toward a result.</p>
    <div class="kinds">${blocks}</div></div>`;
}

function optionsPanel(c) {
  if (!c.options.length) return `<div class="card"><h3>Other options</h3><p class="empty">Every option for this case was funded.</p></div>`;
  const items = c.options.map((o) => {
    const m = o.metrics || {};
    return `<details class="opt"><summary><strong>${esc(o.ad)}</strong> in ${esc(o.scope)} <span class="muted small">${esc(o.label)}</span>
        <span class="tag">${esc(o.category)}</span></summary>
      <div class="body">
        <p class="small">Spend so far ${usd(m.spend_usd)}, confirmed outcomes ${num(m.outcomes, 0)}, primary ${primaryText(c, m)} ${statusTag(m.primary_status)},
          ${esc(c.secondary.metric)} ${m.secondary_pct === null || m.secondary_pct === undefined ? "–" : num(m.secondary_pct) + "%"} ${statusTag(m.secondary_status)}
          (limit ${esc(c.secondary.operator)} ${num(c.secondary.limit_pct)}%, meets: ${m.meets_limit === null || m.meets_limit === undefined ? "unknown" : m.meets_limit ? "yes" : "no"}).</p>
        <p class="reason">Planner: ${esc(o.reason)}</p>
      </div></details>`;
  }).join("");
  return `<div class="card"><h3>Other options (${c.options.length}), and why they were not funded</h3>${items}</div>`;
}

function compareBlock(c) {
  if (!c.v1 || !c.v2) return "";
  const fmt = (a) => a.allocations.map((x) => `${x.ad} in ${x.scope}: ${usd(x.usd)}`).join("; ") + ` (unallocated ${usd(a.unallocated)})`;
  return `<div class="card"><h3>v1 against v2</h3>${c.changed
    ? `<p><strong>v1:</strong> ${esc(fmt(c.v1))}</p><p><strong>v2:</strong> ${esc(fmt(c.v2))}</p>`
    : `<p class="small">Same allocation in v1 and v2: ${esc(fmt(c.v1))}.</p>`}</div>`;
}

function verdictBlock(c) {
  const v = c.verdict_v2;
  if (!v && !c.verdict_v1) return "";
  const notes = v && v.needs_review && v.needs_review.length ? `<ul>${v.needs_review.map((n) => `<li class="small">${esc(n)}</li>`).join("")}</ul>` : "";
  return `<div class="card"><h3>Evaluator</h3>
    <p>v1 verdict: <strong>${esc(c.verdict_v1 || "–")}</strong>; v2 verdict: <strong>${esc(v ? v.verdict : "–")}</strong>
    ${v && v.flags ? `<span class="tag warn">${esc(v.flags)}</span>` : ""}</p>${notes}
    <p class="small muted">PASS: budget, eligibility, caps, secondary limit, evidence and cutoff checks all hold, recomputed from raw data.
      REVIEW: the checks hold but the question has conditions a person or the LLM judge should look at.</p></div>`;
}

function caseView(c) {
  const spent = c.funded.reduce((s, f) => s + Number(f.usd), 0);
  return `
    <div class="card">
      <h2 style="margin-top:0">${esc(c.id)}${c.sample ? ' <span class="tag">worked sample</span>' : ""}</h2>
      <div class="facts">
        <div class="fact"><span class="k">Objective</span><span class="v">${esc(c.objective)}</span></div>
        <div class="fact"><span class="k">Budget</span><span class="v">${usd(c.budget)}</span></div>
        <div class="fact"><span class="k">Secondary limit</span><span class="v">${esc(c.secondary.metric)} ${esc(c.secondary.operator)} ${num(c.secondary.limit_pct)}%</span></div>
        <div class="fact"><span class="k">Evidence cutoff (as_of)</span><span class="v">${esc(c.as_of)}</span></div>
        <div class="fact"><span class="k">Success event</span><span class="v">${esc(c.success_event)}</span></div>
      </div>
      <p class="excerpt">${esc(c.excerpt)}</p>
      <p class="note">Excerpt: first 200 characters of the request, from HackerRank's synthetic dataset.</p>
    </div>
    <div class="card">
      <h3>Funded</h3>
      ${c.funded.length ? metricsTable(c, c.funded) : '<p class="empty">Nothing funded: no option passed every check.</p>'}
      <p>Allocated ${usd(spent)} of ${usd(c.budget)}. <strong>Unallocated: ${usd(c.unallocated)}</strong>.</p>
      ${c.rationale ? `<details class="opt"><summary>Rationale (written from the computed numbers)</summary><div class="body"><p class="small">${esc(c.rationale)}</p></div></details>` : ""}
    </div>
    ${optionsPanel(c)}
    ${rejectedPanel(c)}
    ${verdictBlock(c)}
    ${compareBlock(c)}`;
}

function caseLine(c) {
  const ads = c.funded.map((f) => f.ad).join(", ");
  return `${c.id} ${c.objective} ${ads} ${c.funded.map((f) => f.label).join(" ")} ${c.excerpt}`.toLowerCase();
}

function renderList(q) {
  const list = document.getElementById("case-list");
  const terms = q.toLowerCase().split(/\s+/).filter(Boolean);
  const hits = DATA.cases.filter((c) => terms.every((t) => c._line.includes(t)));
  document.getElementById("count").textContent = `${hits.length} of ${DATA.cases.length} cases`;
  list.innerHTML = hits.map((c) => `<li><button type="button" role="option" data-id="${esc(c.id)}" aria-selected="${c.id === selected}">
      <span class="cid">${esc(c.id)}</span> <span class="tag">${esc(c.objective)}</span>${c.changed ? ' <span class="tag warn">changed in v2</span>' : ""}
      <span class="sub">${c.funded.length ? esc(c.funded.map((f) => `${f.ad} ${usd(f.usd)}`).join(", ")) : "nothing funded"} · unallocated ${usd(c.unallocated)}</span>
    </button></li>`).join("");
}

function selectCase(id) {
  const c = DATA.cases.find((x) => x.id === id);
  if (!c) return;
  selected = id;
  document.getElementById("case-detail").innerHTML = caseView(c);
  document.querySelectorAll("#case-list button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.id === id)));
  if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
}

function guidedSteps(c) {
  const rej = c.rejected.map((r) => `<code>${esc(r.id)}</code> (${esc(KIND_TEXT[r.kind][0].toLowerCase())}: ${esc(r.reason)})`).join("; ");
  const notFunded = c.options.map((o) => `<code>${esc(o.ad)}</code> in ${esc(o.label)}: ${esc(o.category.toLowerCase())}`).join("; ");
  const funded = c.funded.map((f) => `<code>${esc(f.ad)}</code> in ${esc(f.label)} gets ${usd(f.usd)} (rank ${esc(f.rank)})`).join(", then ");
  const spent = c.funded.reduce((s, f) => s + Number(f.usd), 0);
  return [
    `<strong>Read the request.</strong> Objective: ${esc(OBJECTIVE_TEXT[c.objective] || c.objective)}. Budget ${usd(c.budget)}.
      Every funded ad must keep ${esc(c.secondary.metric)} ${esc(c.secondary.operator)} ${num(c.secondary.limit_pct)}%.`,
    `<strong>Apply the cutoff.</strong> Only evidence reported by ${esc(c.as_of)} counts. ${rej ? `Set aside: ${rej}.` : "Nothing had to be set aside."}`,
    `<strong>Check every ad and market.</strong> An option needs a confirmed primary result and a confirmed secondary result that meets the limit,
      in an eligible market. Not funded: ${notFunded || "none"}.`,
    `<strong>Rank and fill.</strong> The passing options are ranked by ${esc(OBJECTIVE_TEXT[c.objective] || c.objective)}; money goes to the best first,
      up to the market's cap and any ad limit. ${funded || "Nothing passed."}`,
    `<strong>Keep the rest.</strong> ${usd(spent)} allocated + ${usd(c.unallocated)} unallocated = ${usd(c.budget)}. Leftover money is never forced into a failing option.`,
  ].map((s) => `<li>${s}</li>`).join("");
}

function renderGuided() {
  const g = DATA.guided;
  if (!g) {
    document.getElementById("guided-case").innerHTML = '<p class="empty">The case_01 trace was not built.</p>';
    return;
  }
  document.getElementById("guided-steps").innerHTML = guidedSteps(g);
  document.getElementById("guided-case").innerHTML = caseView(g);
}

function renderV2() {
  const cols = [["change", "Change"], ["plans_moved", "Plans moved (of 500)"], ["samples", "Samples"], ["rule_tests", "Rule tests"],
    ["validator_problems", "Validator problems"], ["evaluator", "Evaluator PASS / REVIEW / FAIL"]];
  document.getElementById("changes-table").innerHTML =
    `<tr>${cols.map(([, h]) => `<th>${esc(h)}</th>`).join("")}</tr>` +
    DATA.changes.map((r) => `<tr>${cols.map(([k]) => `<td>${esc(r[k])}</td>`).join("")}</tr>`).join("");
  const ch = DATA.cases.filter((c) => c.changed);
  document.getElementById("changed-cases").innerHTML = ch.length
    ? ch.map((c) => `<div class="card"><h3 style="margin-top:0"><a href="#${esc(c.id)}" data-open="${esc(c.id)}">${esc(c.id)}</a></h3>${compareBlock(c)}</div>`).join("")
    : `<p>None. All 500 v2 allocations and unallocated amounts are identical to v1. The v2 rules tighten checks, flag cases for
       review and explain decisions better, but none of them binds on a scored case. Details per change are in
       <code>V2_CHANGES.md</code> in the repository.</p>`;
}

function show(view) {
  document.querySelectorAll(".view").forEach((v) => (v.hidden = v.id !== "view-" + view));
  document.querySelectorAll(".tab").forEach((t) => (t.dataset.view === view ? t.setAttribute("aria-current", "page") : t.removeAttribute("aria-current")));
}

function route() {
  const h = location.hash.replace("#", "");
  if (h === "browse" || h === "v2" || h === "guided") return show(h);
  if (/^case_\d+$/.test(h) && DATA.cases.some((c) => c.id === h)) {
    show("browse");
    selectCase(h);
    return;
  }
  show("guided");
}

async function init() {
  const res = await fetch("data.json");
  DATA = await res.json();
  DATA.cases.forEach((c) => (c._line = caseLine(c)));
  renderGuided();
  renderV2();
  renderList("");
  document.getElementById("search").addEventListener("input", (e) => renderList(e.target.value));
  document.getElementById("case-list").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-id]");
    if (b) selectCase(b.dataset.id);
  });
  document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => {
    show(t.dataset.view);
    history.replaceState(null, "", "#" + t.dataset.view);
  }));
  document.getElementById("changed-cases").addEventListener("click", (e) => {
    const a = e.target.closest("a[data-open]");
    if (a) { e.preventDefault(); show("browse"); selectCase(a.dataset.open); }
  });
  window.addEventListener("hashchange", route);
  route();
}

init().catch((err) => {
  document.querySelector("main").innerHTML = `<p class="empty">Could not load data.json (${esc(err.message)}). Run demo/build_data.py first.</p>`;
});
