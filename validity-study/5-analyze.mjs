// Step 5: does a low MergeGrade score predict a defect fix in the next 90 days? Reads outcomes.csv
// and writes results.md: the fix rate by score quartile, the bottom-versus-top relative risk, and
// a logistic regression that holds file size, other changes and the repository fixed.
//   node 5-analyze.mjs
import { writeFileSync } from "node:fs";
import { FIX_MESSAGE, OUTCOME_DAYS, AS_OF, readCsv } from "./lib.mjs";
import { logistic, quantile, relativeRisk } from "./stats.mjs";

const files = readCsv("outcomes.csv").map((r) => ({
  repo: r.repo,
  score: Number(r.score),
  lines: Math.max(1, Number(r.lines)),
  // Changes that were not fixes: how busy the file was, apart from the outcome itself.
  otherCommits: Number(r.commits) - Number(r.fixes),
  fixed: Number(r.fixed),
}));

const sorted = files.map((f) => f.score).sort((a, b) => a - b);
const cuts = [0.25, 0.5, 0.75].map((q) => quantile(sorted, q));
const quartileOf = (s) => cuts.filter((c) => s > c).length; // 0 = lowest scores
const groups = [0, 1, 2, 3].map((q) => {
  const inQ = files.filter((f) => quartileOf(f.score) === q);
  return { q, n: inQ.length, events: inQ.filter((f) => f.fixed).length, lo: Math.min(...inQ.map((f) => f.score)), hi: Math.max(...inQ.map((f) => f.score)) };
});
const rr = relativeRisk(groups[0], groups[3]);

const repos = [...new Set(files.map((f) => f.repo))].sort();
const X = files.map((f) => [f.score / 10, Math.log(f.lines), Math.log1p(f.otherCommits), ...repos.slice(1).map((r) => (f.repo === r ? 1 : 0))]);
const [, perTen, size, busy] = logistic(X, files.map((f) => f.fixed));
const odds = (c) => `${Math.exp(c.coef).toFixed(2)} (95% CI ${Math.exp(c.coef - 1.96 * c.se).toFixed(2)}–${Math.exp(c.coef + 1.96 * c.se).toFixed(2)})`;
const pct = (g) => `${((g.events / g.n) * 100).toFixed(1)}%`;

writeFileSync(
  "results.md",
  [
    "# MergeGrade score validity study: results",
    "",
    `${files.length} files in ${repos.length} repositories, graded as of ${AS_OF.slice(0, 10)}; outcome: a commit whose message matches \`${FIX_MESSAGE.source}\` touched the file in the next ${OUTCOME_DAYS} days.`,
    "",
    "| Score quartile | Scores | Files | With a fix | Rate |",
    "|---|---|---:|---:|---:|",
    ...groups.map((g) => `| Q${g.q + 1}${g.q === 0 ? " (lowest)" : g.q === 3 ? " (highest)" : ""} | ${g.lo.toFixed(1)}–${g.hi.toFixed(1)} | ${g.n} | ${g.events} | ${pct(g)} |`),
    "",
    rr ? `Relative risk, lowest vs highest quartile: **${rr.rr.toFixed(2)}** (95% CI ${rr.low.toFixed(2)}–${rr.high.toFixed(2)}).` : "Relative risk: undefined (a quartile has no fixes).",
    "",
    "Logistic regression with repository fixed effects (odds ratios):",
    "",
    `- per 10 points of score: ${odds(perTen)} (below 1 means higher scores, fewer fixes)`,
    `- per e-fold of lines: ${odds(size)}`,
    `- per e-fold of other commits: ${odds(busy)}`,
    "",
  ].join("\n"),
);
console.log(readCsv("outcomes.csv").length, "files analysed; see results.md");
