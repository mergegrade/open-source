// V1 analysis (PREREGISTRATION.md): retest ICC(1,1) and per-file range; invariance |Δ| ≤ 2 for
// 95% of variants; per degradation rule, share with Δ < 0 and the mean Δ's 95% t CI; target
// criterion drop (secondary). Δ = variant score − mean of the file's five original scores.
//   node v1-analyze.mjs   → results-v1.md
import { readFileSync, writeFileSync } from "node:fs";

export const RULES = { D1: "naming", D2: "analysability", D3: "comments", D4: "error_handling", D5: "dead_code", D6: "types" };
const INVARIANT = ["I1", "I2", "I3"];
const LLM = ["error_handling", "analysability", "cohesion", "testability", "naming", "comments", "dead_code", "types"];
const mean = (xs) => xs.reduce((s, v) => s + v, 0) / xs.length;
const sd = (xs) => Math.sqrt(xs.reduce((s, v) => s + (v - mean(xs)) ** 2, 0) / (xs.length - 1));

/** Student t 0.975 quantile (Cornish–Fisher expansion; exact enough for df ≥ 5). */
export function t975(df) {
  const z = 1.959964;
  const g1 = (z ** 3 + z) / 4;
  const g2 = (5 * z ** 5 + 16 * z ** 3 + 3 * z) / 96;
  const g3 = (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z) / 384;
  return z + g1 / df + g2 / df ** 2 + g3 / df ** 3;
}

/** ICC(1,1) from groups of equal size k (one-way random effects). */
export function icc1(groups) {
  const k = groups[0].length;
  const n = groups.length;
  const grand = mean(groups.flat());
  const msb = (k * groups.reduce((s, g) => s + (mean(g) - grand) ** 2, 0)) / (n - 1);
  const msw = groups.reduce((s, g) => s + g.reduce((t, v) => t + (v - mean(g)) ** 2, 0), 0) / (n * (k - 1));
  return (msb - msw) / (msb + (k - 1) * msw);
}

const median = (xs) => {
  const s = [...xs].sort((a, b) => a - b);
  return s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2;
};

export function analyse(scores) {
  const scored = scores.filter((s) => s.status === "scored");
  const originals = new Map();
  for (const s of scored.filter((s) => s.kind === "O")) originals.set(s.id, [...(originals.get(s.id) ?? []), s]);
  const complete = [...originals.entries()].filter(([, g]) => g.length === 5);
  const base = new Map(complete.map(([id, g]) => [id, { score: mean(g.map((s) => s.score)), criteria: Object.fromEntries(LLM.map((c) => [c, mean(g.map((s) => s.criteria[c]))])) }]));
  const groups = complete.map(([, g]) => g.map((s) => s.score));
  const ranges = groups.map((g) => Math.max(...g) - Math.min(...g));
  const retestDev = complete.flatMap(([, g]) => g.map((s, i) => Math.abs(s.score - mean(g.filter((_, j) => j !== i).map((x) => x.score)))));
  const retest = { files: complete.length, icc: icc1(groups), medianRange: median(ranges), maxRange: Math.max(...ranges), meanSd: mean(groups.map(sd)) };
  retest.pass = retest.icc >= 0.9 && retest.medianRange <= 2;

  const variants = scored.filter((s) => s.kind !== "O" && base.has(s.id)).map((s) => ({ ...s, delta: s.score - base.get(s.id).score, cdelta: Object.fromEntries(LLM.map((c) => [c, s.criteria[c] - base.get(s.id).criteria[c]])) }));
  const inv = variants.filter((v) => INVARIANT.includes(v.kind));
  const within = inv.filter((v) => Math.abs(v.delta) <= 2).length;
  const invariance = {
    n: inv.length, within, share: within / inv.length, pass: within / inv.length >= 0.95,
    byKind: INVARIANT.map((k) => { const d = inv.filter((v) => v.kind === k).map((v) => v.delta); return { kind: k, n: d.length, meanAbs: mean(d.map(Math.abs)), within: d.filter((x) => Math.abs(x) <= 2).length }; }),
    meanAbsRetest: mean(retestDev), meanAbsInvariant: mean(inv.map((v) => Math.abs(v.delta))),
  };

  const rules = Object.entries(RULES).map(([kind, target]) => {
    const vs = variants.filter((v) => v.kind === kind);
    const d = vs.map((v) => v.delta);
    if (d.length < 15) return { kind, target, n: d.length, verdict: "insufficient", meanDelta: d.length ? mean(d) : NaN };
    const m = mean(d);
    const half = (t975(d.length - 1) * sd(d)) / Math.sqrt(d.length);
    const dropShare = d.filter((x) => x < 0).length / d.length;
    const critDrops = LLM.map((c) => [c, mean(vs.map((v) => v.cdelta[c]))]).sort((a, b) => a[1] - b[1]);
    return { kind, target, n: d.length, meanDelta: m, ci: [m - half, m + half], dropShare, largestDrop: critDrops[0][0], targetDrop: critDrops.find(([c]) => c === target)[1], verdict: dropShare >= 0.8 && m + half < 0 ? "pass" : "fail" };
  });
  const decided = rules.filter((r) => r.verdict !== "insufficient");
  const rulesPassed = decided.filter((r) => r.verdict === "pass").length;
  // Read literally: at least five rules pass (with one rule insufficient, that is all five decided ones).
  const sensitivityPass = rulesPassed >= 5;
  return { retest, invariance, rules, rulesPassed, decided: decided.length, reliable: retest.pass && invariance.pass && sensitivityPass, failed: scores.length - scored.length };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const scores = readFileSync("scores.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l));
  const r = analyse(scores);
  const f = (x, d = 2) => (Number.isFinite(x) ? x.toFixed(d) : "");
  const md = [
    "# V1 results: reliability",
    "",
    `Requests: ${scores.length} (not scored: ${r.failed}). Production engine, noCache, one at a time.`,
    "",
    "## Retest (5 scorings of each original)",
    "",
    `- Files: ${r.retest.files}; ICC(1,1) ${f(r.retest.icc, 3)}; per-file range median ${f(r.retest.medianRange, 1)}, max ${f(r.retest.maxRange, 1)}; mean within-file SD ${f(r.retest.meanSd)}.`,
    `- **${r.retest.pass ? "Pass" : "Fail"}** (ICC ≥ 0.90 and median range ≤ 2).`,
    "",
    "## Invariance (I1 reformat, I2 reorder functions, I3 sort imports)",
    "",
    "| kind | n | mean abs Δ | abs Δ ≤ 2 |",
    "|---|---|---|---|",
    ...r.invariance.byKind.map((k) => `| ${k.kind} | ${k.n} | ${f(k.meanAbs)} | ${k.within} |`),
    "",
    `- ${r.invariance.within} of ${r.invariance.n} (${f(r.invariance.share * 100, 1)}%) within 2 points. **${r.invariance.pass ? "Pass" : "Fail"}** (≥ 95%).`,
    `- Secondary: mean abs Δ ${f(r.invariance.meanAbsInvariant)} vs retest deviation ${f(r.invariance.meanAbsRetest)}.`,
    "",
    "## Sensitivity (rule-based degradations)",
    "",
    "| rule | target criterion | n | mean Δ | 95% CI | share Δ < 0 | largest criterion drop | target drop | verdict |",
    "|---|---|---|---|---|---|---|---|---|",
    ...r.rules.map((x) => `| ${x.kind} | ${x.target} | ${x.n} | ${f(x.meanDelta)} | ${x.ci ? `${f(x.ci[0])} to ${f(x.ci[1])}` : ""} | ${x.dropShare === undefined ? "" : f(x.dropShare * 100, 0) + "%"} | ${x.largestDrop ?? ""} | ${f(x.targetDrop)} | ${x.verdict} |`),
    "",
    `- ${r.rulesPassed} of ${r.decided} decided rules pass.`,
    "",
    `**V1 verdict: ${r.reliable ? "reliable" : "not shown reliable"}** (retest, invariance and ≥ 5 of the 6 rules, insufficient rules left out of the count).`,
    "",
  ].join("\n");
  writeFileSync("results-v1.md", md);
  console.log(md);
}
