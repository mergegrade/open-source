// X1's preregistered main analysis (PREREGISTRATION.md, "Main experiment" and Amendment 1), pure:
// a linear mixed model on log input tokens with side as the fixed effect and task as the random
// effect, the clean/messy ratio with a 95% CI, the decision rule, and the secondary splits.
//
// Model (primary, as preregistered: side fixed, task random). log(inputTokens) ~ 1 + clean +
// (1 | task), fitted by REML; clean = 1 on the better-scored side, so exp(β_clean) is the
// clean/messy ratio. Sensitivity (labelled, not used for the verdict): a random side slope per
// task, (1 + clean | task), the between-task variation Amendment 1 sized the experiment with.
// The 95% CI uses Student's t with (tasks − 1) degrees of freedom.
// Runs with a harness error are left out, as in the pilot.
import { fitLmm, tQuantile } from "./mixed.mjs";

export const DECISION = { effect: 0.95, upper: 1, nullHigh: 1.02, nullLow: 0.95 };

/** The preregistered decision rule on the clean/messy input-token ratio and its 95% CI. */
export function decide({ ratio, low, high }) {
  if (ratio <= DECISION.effect && high < DECISION.upper) return "agents spend less on better-scored code";
  if (high <= DECISION.nullHigh && low >= DECISION.nullLow) return "no meaningful effect";
  return "inconclusive";
}

/** Each trial's latest attempt (main.csv keeps every attempt of a re-run trial). */
export function latestAttempts(rows) {
  const last = new Map();
  for (const r of rows) last.set(r.id ?? `${last.size}`, r);
  return [...last.values()];
}

const usable = (rows) => rows.filter((r) => Number(r.harnessError) === 0);

/** log of a measure: plain log for input tokens (always > 0), log(1 + x) for the counts that
 *  can be 0, as in the pilot. */
const logOf = (key) => (key === "inputTokens" ? (r) => Math.log(Number(r[key])) : (r) => Math.log1p(Number(r[key])));

/** Fit one measure; returns the clean/messy ratio with its 95% CI and the model's variances. */
export function sideEffect(rows, key = "inputTokens", { slope = false } = {}) {
  const ok = usable(rows).filter((r) => Number.isFinite(logOf(key)(r)));
  const tasks = new Set(ok.map((r) => r.task)).size;
  if (tasks < 2) return null;
  const clean = (r) => (r.side === "clean" ? 1 : 0);
  const fit = fitLmm(ok, { y: logOf(key), x: (r) => [1, clean(r)], z: (r) => (slope ? [1, clean(r)] : [1]), group: (r) => r.task });
  const half = tQuantile(0.975, tasks - 1) * fit.se[1];
  return {
    key, slope, runs: ok.length, tasks,
    ratio: Math.exp(fit.beta[1]), low: Math.exp(fit.beta[1] - half), high: Math.exp(fit.beta[1] + half),
    se: fit.se[1], residualSd: Math.sqrt(fit.sigma2), slopeSd: slope ? Math.sqrt(fit.randomCov[1][1]) : 0, taskSd: Math.sqrt(fit.randomCov[0][0]),
  };
}

export const SECONDARY = ["outputTokens", "turns", "reads", "revisits", "edits", "editedLines", "durationMs"];

/** Pass counts per side (hidden test and type check), over runs without a harness error. */
export function passRates(rows) {
  const ok = usable(rows);
  const rate = (side) => {
    const r = ok.filter((x) => x.side === side);
    return { passed: r.filter((x) => Number(x.passed) === 1).length, runs: r.length };
  };
  return { clean: rate("clean"), messy: rate("messy") };
}

/** Everything the main report shows. */
export function mainSummary(allRows) {
  const rows = latestAttempts(allRows);
  const primary = sideEffect(rows, "inputTokens");
  const byDirection = ["degrade", "refactor"].map((d) => ({ direction: d, ...sideEffect(rows.filter((r) => r.direction === d)), passes: passRates(rows.filter((r) => r.direction === d)) }));
  const pairs = [...new Set(rows.map((r) => r.pair))].sort().map((p) => ({ pair: p, ...sideEffect(rows.filter((r) => r.pair === p), "inputTokens", { slope: false }) }));
  return {
    runs: rows.length,
    attempts: allRows.length,
    retried: rows.filter((r) => Number(r.attempt ?? 1) > 1).length,
    harnessErrors: rows.filter((r) => Number(r.harnessError) === 1).length,
    primary,
    verdict: primary ? decide(primary) : "not estimable",
    randomSlope: sideEffect(rows, "inputTokens", { slope: true }),
    secondary: SECONDARY.map((k) => sideEffect(rows, k)),
    byDirection,
    pairs,
    passes: passRates(rows),
  };
}

const f3 = (x) => (Number.isFinite(x) ? x.toFixed(3) : "–");
const ci = (s) => (s ? `${f3(s.ratio)} (${f3(s.low)}–${f3(s.high)})` : "not estimable");
const pct = ({ passed, runs }) => `${passed}/${runs}`;

/** results-main.md. */
export function mainMarkdown(rows) {
  const s = mainSummary(rows);
  return [
    "# X1 main experiment: results",
    "",
    `${s.runs} trials (${s.attempts} attempts; ${s.retried} trials re-run after a harness error), ${s.harnessErrors} still with a harness error (left out). Preregistered in PREREGISTRATION.md (Amendment 1).`,
    "",
    "Ratio **clean / messy** (better-scored over worse-scored version) of each measure, from a linear mixed model on the log measure with side as the fixed effect and task as a random effect (random intercept; REML; 95% CI with t on tasks − 1 df). **Below 1 means the agent spent less on the better-scored version.**",
    "",
    "| Measure | Runs | Tasks | Ratio clean/messy (95% CI) | Between-task SD (log) | Residual SD (log) |",
    "|---|---:|---:|---|---:|---:|",
    ...[s.primary, ...s.secondary].filter(Boolean).map((m, i) => `| ${i === 0 ? "★ " : ""}${m.key} | ${m.runs} | ${m.tasks} | ${ci(m)} | ${f3(m.taskSd)} | ${f3(m.residualSd)} |`),
    "",
    `**Verdict (preregistered rule on input tokens): ${s.verdict}.** Rule: ratio ≤ 0.95 with upper bound < 1 → agents spend less on better-scored code; upper bound ≤ 1.02 and lower bound ≥ 0.95 → no meaningful effect; otherwise inconclusive.`,
    "",
    `Pass rate (hidden test and type check): clean ${pct(s.passes.clean)}, messy ${pct(s.passes.messy)}.`,
    "",
    "## Sensitivity and secondary splits (not used for the verdict)",
    "",
    "| Model | Runs | Tasks | Input tokens clean/messy (95% CI) | Clean passed | Messy passed |",
    "|---|---:|---:|---|---:|---:|",
    `| Sensitivity: random side slope per task (1 + clean \\| task) | ${s.randomSlope?.runs ?? 0} | ${s.randomSlope?.tasks ?? 0} | ${ci(s.randomSlope)} | | |`,
    ...s.byDirection.map((d) => `| Direction: ${d.direction} | ${d.runs ?? 0} | ${d.tasks ?? 0} | ${ci(d.ratio ? d : null)} | ${pct(d.passes.clean)} | ${pct(d.passes.messy)} |`),
    "",
    "| Pair | Runs | Tasks | Input tokens clean/messy (95% CI) |",
    "|---|---:|---:|---|",
    ...s.pairs.map((p) => `| ${p.pair} | ${p.runs ?? 0} | ${p.tasks ?? 0} | ${ci(p.ratio ? p : null)} |`),
    "",
  ].join("\n");
}
