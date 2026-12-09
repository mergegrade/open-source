// V5 analysis (PREREGISTRATION.md): partial Spearman ρ between each criterion score and its
// rule-based measure, controlling for log(lines) (ranks residualized by least squares), a
// 1,000-resample bootstrap CI by file, and the discriminant reference (the same measure's mean
// |partial ρ| with the other seven LLM criteria).
//   node v5-analyze.mjs   → results-v5.md
import { readFileSync, writeFileSync } from "node:fs";
import { parseCsv } from "../validity-study/csv.mjs";
import { rng, SEED } from "./sample.mjs";

export const LLM = ["error_handling", "analysability", "cohesion", "testability", "naming", "comments", "dead_code", "types"];
export const PAIRS = [
  { criterion: "analysability", measure: "m_indent", sign: -1, label: "max indentation depth" },
  { criterion: "naming", measure: "m_shortNames", sign: -1, label: "1–2 character names share" },
  { criterion: "comments", measure: "m_comments", sign: 1, label: "comment line share" },
  { criterion: "error_handling", measure: "m_swallow", sign: -1, label: "dummy/log-only handler share" },
  { criterion: "dead_code", measure: "m_dup", sign: -1, label: "within-file duplicated lines %" },
  { criterion: "types", measure: "m_types", sign: 1, label: "typedness (TS: −any/100 lines; Py: annotated params)" },
];
const MIN_N = 50;
const BOOT = 1000;

/** Average ranks (ties share the mean rank). */
export function ranks(xs) {
  const order = xs.map((x, i) => [x, i]).sort((a, b) => a[0] - b[0]);
  const r = new Array(xs.length);
  for (let i = 0; i < order.length; ) {
    let j = i;
    while (j + 1 < order.length && order[j + 1][0] === order[i][0]) j++;
    for (let k = i; k <= j; k++) r[order[k][1]] = (i + j) / 2 + 1;
    i = j + 1;
  }
  return r;
}

/** Residuals of y after least squares on the columns of X (an intercept is added). */
export function residuals(y, X) {
  const n = y.length;
  const cols = [new Array(n).fill(1), ...X];
  const p = cols.length;
  const A = cols.map((ci) => cols.map((cj) => ci.reduce((s, v, k) => s + v * cj[k], 0)));
  const b = cols.map((ci) => ci.reduce((s, v, k) => s + v * y[k], 0));
  for (let i = 0; i < p; i++) {
    let piv = i;
    for (let r = i + 1; r < p; r++) if (Math.abs(A[r][i]) > Math.abs(A[piv][i])) piv = r;
    [A[i], A[piv]] = [A[piv], A[i]];
    [b[i], b[piv]] = [b[piv], b[i]];
    for (let r = 0; r < p; r++) {
      if (r === i || A[i][i] === 0) continue;
      const f = A[r][i] / A[i][i];
      for (let c = i; c < p; c++) A[r][c] -= f * A[i][c];
      b[r] -= f * b[i];
    }
  }
  const beta = b.map((v, i) => (A[i][i] === 0 ? 0 : v / A[i][i]));
  return y.map((v, k) => v - cols.reduce((s, c, i) => s + beta[i] * c[k], 0));
}

export function pearson(a, b) {
  const n = a.length;
  const ma = a.reduce((s, v) => s + v, 0) / n;
  const mb = b.reduce((s, v) => s + v, 0) / n;
  let sab = 0, saa = 0, sbb = 0;
  for (let i = 0; i < n; i++) {
    sab += (a[i] - ma) * (b[i] - mb);
    saa += (a[i] - ma) ** 2;
    sbb += (b[i] - mb) ** 2;
  }
  return saa && sbb ? sab / Math.sqrt(saa * sbb) : 0;
}

/** Partial Spearman ρ of x and y given controls (each a column), all rank-transformed. */
export function partialSpearman(x, y, controls) {
  const rc = controls.map(ranks);
  return pearson(residuals(ranks(x), rc), residuals(ranks(y), rc));
}

/** Rows carrying the measure, with the types measure built per language as preregistered.
 *  (parseCsv leaves a trailing empty field undefined, so missing is "" or undefined.) */
export function withMeasure(rows, pair) {
  const value = (r) => {
    if (pair.measure !== "m_types") return r[pair.measure];
    return r.language === "python" ? r.m_pyAnnotated : r.m_tsAny === "" || r.m_tsAny === undefined ? "" : String(-Number(r.m_tsAny));
  };
  const present = (v) => v !== undefined && v !== "" && Number.isFinite(Number(v));
  return rows.filter((r) => present(value(r)) && present(r[pair.criterion])).map((r) => ({ ...r, x: Number(value(r)) }));
}

function estimate(rows, pair) {
  const logLines = rows.map((r) => Math.log(Number(r.lines)));
  const controls = pair.measure === "m_types" ? [logLines, rows.map((r) => (r.language === "python" ? 1 : 0))] : [logLines];
  const rho = (criterion) => partialSpearman(rows.map((r) => Number(r[criterion])), rows.map((r) => r.x), controls);
  return { rho: rho(pair.criterion), others: LLM.filter((c) => c !== pair.criterion).map(rho) };
}

export function analysePair(all, pair, random) {
  const rows = withMeasure(all, pair);
  if (rows.length < MIN_N) return { ...pair, n: rows.length, verdict: "insufficient" };
  const { rho, others } = estimate(rows, pair);
  const boot = [];
  for (let b = 0; b < BOOT; b++) boot.push(estimate(Array.from({ length: rows.length }, () => rows[Math.floor(random() * rows.length)]), pair).rho);
  boot.sort((a, b) => a - b);
  const ci = [boot[Math.floor(0.025 * BOOT)], boot[Math.ceil(0.975 * BOOT) - 1]];
  const reference = others.reduce((s, v) => s + Math.abs(v), 0) / others.length;
  const pass = Math.sign(rho) === pair.sign && Math.abs(rho) >= 0.4 && (ci[0] > 0 || ci[1] < 0) && Math.abs(rho) > reference;
  return { ...pair, n: rows.length, rho, ci, reference, verdict: pass ? "pass" : "fail" };
}

export function verdict(results) {
  const sufficient = results.filter((r) => r.verdict !== "insufficient");
  const passed = sufficient.filter((r) => r.verdict === "pass").length;
  return { passed, of: sufficient.length, label: passed >= 4 ? "valid" : passed >= 2 ? "weak" : "not shown" };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const rows = parseCsv(readFileSync("measures.csv", "utf8"));
  const random = rng(SEED);
  const results = PAIRS.map((p) => analysePair(rows, p, random));
  const v = verdict(results);
  const f = (x) => (x === undefined ? "" : x.toFixed(2));
  const md = [
    "# V5 results: criterion validity",
    "",
    `M2 files: ${rows.length}. Partial Spearman ρ controlling log(lines); 95% bootstrap CI (1,000, seed ${SEED}).`,
    "",
    "| criterion | measure | expected | n | partial ρ | 95% CI | other criteria mean abs ρ | verdict |",
    "|---|---|---|---|---|---|---|---|",
    ...results.map((r) => `| ${r.criterion} | ${r.label} | ${r.sign > 0 ? "+" : "−"} | ${r.n} | ${f(r.rho)} | ${r.ci ? `${f(r.ci[0])} to ${f(r.ci[1])}` : ""} | ${f(r.reference)} | ${r.verdict} |`),
    "",
    `**V5 verdict: ${v.label}** (${v.passed} of ${v.of} sufficient pairs pass; valid ≥ 4, weak 2–3).`,
    "",
  ].join("\n");
  writeFileSync("results-v5.md", md);
  console.log(md);
}
