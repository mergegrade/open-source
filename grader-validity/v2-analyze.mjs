// V2 analysis (V2-PREREGISTRATION.md): share of file changes whose score rose (Δ > 0) among
// refactors and matched controls, the difference with a 2,000-resample bootstrap CI over refactor
// commits (a pair goes with its refactor commit), and secondary summaries.
//   node v2-analyze.mjs [--conventional]   → results-v2[-conventional].md
import { readFileSync, writeFileSync } from "node:fs";
import { parseCsv } from "../validity-study/csv.mjs";
import { rng, SEED } from "./sample.mjs";
import { changeKey } from "./v2-score.mjs";

const BOOT = 2000;
const LLM = ["error_handling", "analysability", "cohesion", "testability", "naming", "comments", "dead_code", "types"];
const mean = (xs) => xs.reduce((s, v) => s + v, 0) / xs.length;

/** Pairs with both sides scored: {pair, commit, refactor: {delta,...}, control: {...}}. */
export function scoredPairs(rows, scores) {
  const byKey = new Map(scores.map((s) => [s.key, s]));
  const side = (r) => {
    const s = byKey.get(changeKey(r));
    if (!s || s.before.status !== "scored" || s.after.status !== "scored") return null;
    return {
      delta: s.after.score - s.before.score, before: s.before.score, after: s.after.score, language: r.path.endsWith(".py") ? "python" : "javascript",
      logLines: Math.log(Number(r.linesAfter) / Number(r.linesBefore)), churn: (Number(r.added) + Number(r.deleted)) / Number(r.linesBefore),
      cdelta: Object.fromEntries(LLM.map((c) => [c, s.after.criteria[c] - s.before.criteria[c]])),
    };
  };
  const out = [];
  for (const [pair, group] of Object.entries(Object.groupBy(rows, (r) => r.pair))) {
    const rf = group.find((r) => r.group === "refactor");
    const ct = group.find((r) => r.group === "control");
    const a = side(rf);
    const b = side(ct);
    if (a && b) out.push({ pair, commit: rf.sha, refactor: a, control: b });
  }
  return out;
}

const share = (ps, g) => ps.filter((p) => p[g].delta > 0).length / ps.length;

export function primary(ps, random) {
  const refactorShare = share(ps, "refactor");
  const controlShare = share(ps, "control");
  const clusters = Object.values(Object.groupBy(ps, (p) => p.commit));
  const diffs = [];
  for (let b = 0; b < BOOT; b++) {
    const sample = Array.from({ length: clusters.length }, () => clusters[Math.floor(random() * clusters.length)]).flat();
    diffs.push(share(sample, "refactor") - share(sample, "control"));
  }
  diffs.sort((x, y) => x - y);
  const ci = [diffs[Math.floor(0.025 * BOOT)], diffs[Math.ceil(0.975 * BOOT) - 1]];
  const diff = refactorShare - controlShare;
  const verdict = refactorShare >= 0.65 && diff >= 0.15 && ci[0] > 0 ? "pass" : ci[0] >= -0.05 && ci[1] <= 0.05 ? "no effect" : "inconclusive";
  return { n: ps.length, commits: clusters.length, refactorShare, controlShare, diff, ci, verdict };
}

/** OLS with commit-clustered standard errors; returns the coefficient and SE of `refactor`. */
export function clusteredOls(rows) {
  const X = rows.map((r) => [1, r.refactor, r.logLines, r.churn, r.python]);
  const y = rows.map((r) => r.delta);
  const p = X[0].length;
  const xtx = Array.from({ length: p }, (_, i) => Array.from({ length: p }, (_, j) => X.reduce((s, x) => s + x[i] * x[j], 0)));
  const inv = invert(xtx);
  const xty = Array.from({ length: p }, (_, i) => X.reduce((s, x, k) => s + x[i] * y[k], 0));
  const beta = inv.map((row) => row.reduce((s, v, j) => s + v * xty[j], 0));
  const resid = y.map((v, k) => v - X[k].reduce((s, x, j) => s + x * beta[j], 0));
  const meat = Array.from({ length: p }, () => new Array(p).fill(0));
  for (const idx of Object.values(Object.groupBy(rows.map((r, k) => k), (k) => rows[k].commit))) {
    const u = Array.from({ length: p }, (_, i) => idx.reduce((s, k) => s + X[k][i] * resid[k], 0));
    for (let i = 0; i < p; i++) for (let j = 0; j < p; j++) meat[i][j] += u[i] * u[j];
  }
  const v = mul(mul(inv, meat), inv);
  return { coef: beta[1], se: Math.sqrt(v[1][1]) };
}

function mul(a, b) {
  return a.map((row) => b[0].map((_, j) => row.reduce((s, v, k) => s + v * b[k][j], 0)));
}

function invert(m) {
  const n = m.length;
  const a = m.map((row, i) => [...row, ...Array.from({ length: n }, (_, j) => (i === j ? 1 : 0))]);
  for (let i = 0; i < n; i++) {
    let piv = i;
    for (let r = i + 1; r < n; r++) if (Math.abs(a[r][i]) > Math.abs(a[piv][i])) piv = r;
    [a[i], a[piv]] = [a[piv], a[i]];
    const d = a[i][i];
    for (let c = 0; c < 2 * n; c++) a[i][c] /= d;
    for (let r = 0; r < n; r++) {
      if (r === i) continue;
      const f = a[r][i];
      for (let c = 0; c < 2 * n; c++) a[r][c] -= f * a[i][c];
    }
  }
  return a.map((row) => row.slice(n));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const conventional = process.argv.includes("--conventional");
  const suffix = conventional ? "-conventional" : "";
  // V2b: V2_PAIRS, V2_SCORES, V2_OUT and V2_TITLE point the same analysis at its own files.
  const rows = parseCsv(readFileSync(process.env.V2_PAIRS ?? `v2-pairs${suffix}.csv`, "utf8"));
  const scores = readFileSync(process.env.V2_SCORES ?? "v2-scores.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l));
  const ps = scoredPairs(rows, scores);
  const r = primary(ps, rng(SEED));
  const long = ps.flatMap((p) => ["refactor", "control"].map((g) => ({ ...p[g], commit: p.commit, refactor: g === "refactor" ? 1 : 0, python: p[g].language === "python" ? 1 : 0 })));
  const ols = clusteredOls(long);
  const f = (x, d = 2) => x.toFixed(d);
  const pct = (x) => `${(x * 100).toFixed(1)}%`;
  const lang = ["javascript", "python"].map((l) => {
    const s = ps.filter((p) => p.refactor.language === l);
    return s.length ? `| ${l} | ${s.length} | ${pct(share(s, "refactor"))} | ${pct(share(s, "control"))} | ${f(mean(s.map((p) => p.refactor.delta)))} | ${f(mean(s.map((p) => p.control.delta)))} |` : `| ${l} | 0 | | | | |`;
  });
  const crit = LLM.map((c) => [c, mean(ps.map((p) => p.refactor.cdelta[c])), mean(ps.map((p) => p.control.cdelta[c]))]).sort((a, b) => b[1] - b[2] - (a[1] - a[2]));
  const md = [
    process.env.V2_TITLE ?? `# V2 results${conventional ? " (fallback: conventional refactor commits)" : ""}`,
    "",
    `Pairs with both sides scored: ${r.n} (of ${new Set(rows.map((x) => x.pair)).size}), refactor commits ${r.commits}.`,
    "",
    "## Primary",
    "",
    `- Score rose (Δ > 0): refactors ${pct(r.refactorShare)}, controls ${pct(r.controlShare)}; difference ${f(r.diff * 100, 1)} points, 95% CI ${f(r.ci[0] * 100, 1)} to ${f(r.ci[1] * 100, 1)} (bootstrap over refactor commits, ${BOOT}).`,
    `- **Verdict: ${r.verdict}** (pass: refactor share ≥ 65%, difference ≥ 15 points, CI lower bound > 0; no effect: CI within ±5).`,
    "",
    "## Secondary",
    "",
    `- Mean Δ: refactors ${f(mean(ps.map((p) => p.refactor.delta)))}, controls ${f(mean(ps.map((p) => p.control.delta)))}.`,
    `- OLS Δ ~ refactor + log(after/before lines) + changed share + Python, commit-clustered: refactor ${f(ols.coef)} points (SE ${f(ols.se)}, 95% CI ${f(ols.coef - 1.96 * ols.se)} to ${f(ols.coef + 1.96 * ols.se)}).`,
    "",
    "| language | pairs | refactor rose | control rose | refactor mean Δ | control mean Δ |",
    "|---|---|---|---|---|---|",
    ...lang,
    "",
    "Criteria, mean change (refactor vs control), largest refactor advantage first:",
    "",
    "| criterion | refactor | control |",
    "|---|---|---|",
    ...crit.map(([c, a, b]) => `| ${c} | ${f(a)} | ${f(b)} |`),
    "",
  ].join("\n");
  writeFileSync(process.env.V2_OUT ?? `results-v2${suffix}.md`, md);
  console.log(md);
}
