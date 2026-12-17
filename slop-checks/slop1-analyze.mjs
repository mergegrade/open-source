// Analysis step of SLOP1-PREREGISTRATION.md: precision per threshold set, planted recall, time, truncation,
// flagged-PR rates by group, labeller agreement. Writes slop1-results.md and slop1-results.json.
import { writeFileSync } from "node:fs";

export const PASS = { precision: 0.9, recall: 0.8, p95ms: 25_000, truncated: 0.1 };
const SETS = ["t100", "t50"];
const KINDS = ["agent_merged", "agent_closed", "human"];
const CORRECT = new Set(["call", "extract"]);
const LABELS = new Set(["call", "extract", "no"]);

/** Wilson 95% interval for k of n. */
export function wilson(k, n, z = 1.96) {
  if (!n) return [null, null];
  const p = k / n, d = 1 + (z * z) / n;
  const mid = (p + (z * z) / (2 * n)) / d;
  const half = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return [Math.max(0, mid - half), Math.min(1, mid + half)];
}

export function quantile(values, q) {
  if (!values.length) return null;
  const s = [...values].sort((a, b) => a - b);
  const pos = (s.length - 1) * q, lo = Math.floor(pos), hi = Math.ceil(pos);
  return s[lo] + (s[hi] - s[lo]) * (pos - lo);
}

const byN = (rows) => new Map(rows.filter((r) => LABELS.has(r.label)).map((r) => [Number(r.n), r.label]));

/** Final label: the user's where the user read the item, else the two labellers' label when they agree. */
export function finalLabels(review, claude, openai, user) {
  const c = byN(claude), o = byN(openai), u = byN(user);
  return review.map((it) => {
    const n = Number(it.n);
    const agreed = c.get(n) && c.get(n) === o.get(n) ? c.get(n) : null;
    const label = u.get(n) ?? agreed;
    return { ...it, n, claude: c.get(n) ?? null, openai: o.get(n) ?? null, user: u.get(n) ?? null, label, source: u.has(n) ? "user" : agreed ? "agreed" : "pending" };
  });
}

export function precision(items, set) {
  const mine = items.filter((it) => it.sets.split("+").includes(set));
  const labelled = mine.filter((it) => it.label);
  const correct = labelled.filter((it) => CORRECT.has(it.label)).length;
  return { flagged_items: mine.length, labelled: labelled.length, pending: mine.length - labelled.length, correct, precision: labelled.length ? correct / labelled.length : null, ci: wilson(correct, labelled.length) };
}

export function recall(seeded, set, variant) {
  const rows = seeded.filter((r) => r.status === "ok" && r.variant === variant);
  const found = rows.filter((r) => r[`found_${set}`] === "1").length;
  return { planted: rows.length, found, recall: rows.length ? found / rows.length : null, ci: wilson(found, rows.length) };
}

export function groupRates(prs, clones, set) {
  const ok = prs.filter((p) => p.status === "ok");
  return Object.fromEntries(KINDS.map((kind) => {
    const rows = ok.filter((p) => p.kind === kind);
    const flagged = rows.filter((p) => Number(p[set]) > 0).length;
    const added = rows.reduce((s, p) => s + Number(p.added_lines || 0), 0);
    const total = rows.reduce((s, p) => s + Number(p[set] || 0), 0);
    return [kind, { prs: rows.length, flagged, rate: rows.length ? flagged / rows.length : null, ci: wilson(flagged, rows.length), added_lines: added, clones: total, per_1k_added: added ? (1000 * total) / added : null }];
  }));
}

export function kindShare(clones, prs, set) {
  const ok = new Set(prs.filter((p) => p.status === "ok").map((p) => `${p.repo}#${p.pr}`));
  const rows = clones.filter((c) => c.set === set && ok.has(`${c.repo}#${c.pr}`));
  const existing = rows.filter((c) => c.clone_kind === "existing").length;
  return { listed: rows.length, existing, within_pr: rows.length - existing };
}

/** Agreement of the two labellers on items both labelled: three-way and correct-or-not, with Cohen's kappa. */
export function agreement(items) {
  const both = items.filter((it) => it.claude && it.openai);
  const same = both.filter((it) => it.claude === it.openai).length;
  const bin = (l) => CORRECT.has(l);
  const a = both.filter((it) => bin(it.claude)).length / (both.length || 1);
  const b = both.filter((it) => bin(it.openai)).length / (both.length || 1);
  const po = both.filter((it) => bin(it.claude) === bin(it.openai)).length / (both.length || 1);
  const pe = a * b + (1 - a) * (1 - b);
  return { both: both.length, same3: same, agree3: both.length ? same / both.length : null, agree2: both.length ? po : null, kappa2: both.length && pe < 1 ? (po - pe) / (1 - pe) : null };
}

export function decide(sets) {
  const passing = Object.entries(sets).filter(([, s]) => s.passes);
  if (!passing.length) return { chosen: null, verdict: "not shown" };
  passing.sort((x, y) => y[1].precision.correct - x[1].precision.correct);
  return { chosen: passing[0][0], verdict: `shown at ${passing[0][0]}` };
}

export function computeResults({ prs, clones, seeded, review, claude, openai, user }) {
  const items = finalLabels(review, claude, openai, user);
  const ok = prs.filter((p) => p.status === "ok");
  const ms = ok.map((p) => Number(p.ms)).filter(Number.isFinite);
  const p95 = quantile(ms, 0.95);
  const truncated = ok.filter((p) => p.truncated === "1").length;
  // Amendment 2: time per set = depth-1 fetch and checkout + that set's jscpd run, and it is part of the pass.
  const split = ok.some((p) => p.ms_fetch !== undefined && p.ms_fetch !== "");
  const sets = Object.fromEntries(SETS.map((set) => {
    const pr = precision(items, set), rc = recall(seeded, set, "exact");
    const setMs = split ? ok.map((p) => Number(p.ms_fetch) + Number(p[`ms_${set}`])).filter(Number.isFinite) : [];
    const time = split ? { p50_ms: quantile(setMs, 0.5), p95_ms: quantile(setMs, 0.95), passes: quantile(setMs, 0.95) <= PASS.p95ms } : null;
    const passes = pr.pending === 0 && pr.precision !== null && pr.precision >= PASS.precision && rc.recall !== null && rc.recall >= PASS.recall && (!time || time.passes);
    return [set, { precision: pr, recall_exact: rc, recall_renamed: recall(seeded, set, "renamed"), groups: groupRates(prs, clones, set), kinds: kindShare(clones, prs, set), time, passes }];
  }));
  const status = {};
  for (const p of prs) status[p.status] = (status[p.status] ?? 0) + 1;
  const labelCounts = {};
  for (const it of items) labelCounts[it.label ?? "pending"] = (labelCounts[it.label ?? "pending"] ?? 0) + 1;
  return {
    prs: prs.length, status, items: items.length, label_counts: labelCounts, label_sources: count(items.map((i) => i.source)),
    time: { ok_prs: ms.length, p50_ms: quantile(ms, 0.5), p95_ms: p95, passes: p95 !== null && p95 <= PASS.p95ms },
    truncated: { prs: truncated, share: ok.length ? truncated / ok.length : null, within_limit: ok.length ? truncated / ok.length <= PASS.truncated : null },
    sets, agreement: agreement(items), decision: decide(sets), seeded_errors: seeded.filter((r) => r.status !== "ok").length,
  };
}

const count = (xs) => xs.reduce((m, x) => ({ ...m, [x]: (m[x] ?? 0) + 1 }), {});
const pct = (x) => (x === null || x === undefined ? "–" : `${(100 * x).toFixed(1)}%`);
const ci = ([lo, hi]) => (lo === null ? "" : ` (${pct(lo)}–${pct(hi)})`);

export function renderMarkdown(r) {
  const L = [];
  L.push("# AI slop check 1: validation results", "", "Generated by `node slop1-run.mjs analyze` from the committed CSV files (SLOP1-PREREGISTRATION.md).", "");
  L.push(`**Decision: ${r.decision.verdict}.**`, "");
  L.push(`PRs: ${r.prs} (${Object.entries(r.status).map(([k, v]) => `${k} ${v}`).join(", ")}). Items labelled: ${r.items} (${Object.entries(r.label_counts).map(([k, v]) => `${k} ${v}`).join(", ")}; sources ${Object.entries(r.label_sources).map(([k, v]) => `${k} ${v}`).join(", ")}).`, "");
  L.push("| Measure | Pass | t100 | t50 |", "|---|---|---|---|");
  const s = r.sets;
  L.push(`| Precision | ≥ 90% | ${pct(s.t100.precision.precision)} ${s.t100.precision.correct}/${s.t100.precision.labelled}${ci(s.t100.precision.ci)} | ${pct(s.t50.precision.precision)} ${s.t50.precision.correct}/${s.t50.precision.labelled}${ci(s.t50.precision.ci)} |`);
  L.push(`| Planted exact copies found | ≥ 80% | ${pct(s.t100.recall_exact.recall)} ${s.t100.recall_exact.found}/${s.t100.recall_exact.planted} | ${pct(s.t50.recall_exact.recall)} ${s.t50.recall_exact.found}/${s.t50.recall_exact.planted} |`);
  L.push(`| Planted renamed copies found (report only) | – | ${pct(s.t100.recall_renamed.recall)} ${s.t100.recall_renamed.found}/${s.t100.recall_renamed.planted} | ${pct(s.t50.recall_renamed.recall)} ${s.t50.recall_renamed.found}/${s.t50.recall_renamed.planted} |`);
  if (s.t100.time) L.push(`| Time p95 (fetch + this set) | ≤ 25 s | ${(s.t100.time.p95_ms / 1000).toFixed(1)} s | ${(s.t50.time.p95_ms / 1000).toFixed(1)} s |`);
  L.push(`| Set passes | | ${s.t100.passes ? "yes" : "no"} | ${s.t50.passes ? "yes" : "no"} |`, "");
  L.push(`Time per ok PR (checkout + both sets): p50 ${(r.time.p50_ms / 1000).toFixed(1)} s, p95 ${(r.time.p95_ms / 1000).toFixed(1)} s (pass ≤ 25 s: ${r.time.passes ? "yes" : "no"}). Truncated: ${r.truncated.prs} of ok PRs, ${pct(r.truncated.share)} (≤ 10%: ${r.truncated.within_limit ? "yes" : "no"}).`, "");
  L.push("## Flagged PRs by group (report only)", "", "| Set | Group | ok PRs | Flagged | Rate | Clones per 1,000 added lines |", "|---|---|---|---|---|---|");
  for (const set of SETS) for (const [k, g] of Object.entries(s[set].groups)) L.push(`| ${set} | ${k} | ${g.prs} | ${g.flagged} | ${pct(g.rate)}${ci(g.ci)} | ${g.per_1k_added === null ? "–" : g.per_1k_added.toFixed(2)} |`);
  L.push("", `Listed clones (at most 20 per PR): t100 existing ${s.t100.kinds.existing} / within PR ${s.t100.kinds.within_pr}; t50 existing ${s.t50.kinds.existing} / within PR ${s.t50.kinds.within_pr}.`, "");
  const a = r.agreement;
  L.push("## Labellers", "", `Both labelled ${a.both} items: same label ${pct(a.agree3)}, same correct-or-not ${pct(a.agree2)}, kappa ${a.kappa2 === null ? "–" : a.kappa2.toFixed(2)}.`, "");
  return L.join("\n") + "\n";
}

export async function analyze(ctx) {
  const r = computeResults({
    prs: ctx.readCsv("slop1-prs.csv"), clones: ctx.readCsv("slop1-clones.csv"), seeded: ctx.readCsv("slop1-seeded.csv"),
    review: ctx.readCsv("slop1-review.csv"), claude: ctx.readCsv("slop1-labels-claude.csv"), openai: ctx.readCsv("slop1-labels-openai.csv"), user: ctx.readCsv("slop1-labels-user.csv"),
  });
  writeFileSync(ctx.out("slop1-results.json"), JSON.stringify(r, null, 2) + "\n");
  writeFileSync(ctx.out("slop1-results.md"), renderMarkdown(r));
  console.log(renderMarkdown(r));
}
