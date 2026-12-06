// Step 5's analysis, pure: from outcome rows to the fix rate by score quartile, the relative risk
// of the lowest quartile against the highest, a logistic regression, and the results page.
import { logistic, quantile, relativeRisk } from "./stats.mjs";
import { AS_OF, FIX_MESSAGE, OUTCOME_DAYS } from "./study.mjs";

/** outcomes.csv rows as numbers. "Other commits" are the changes that were not fixes: how busy
 *  the file was, apart from the outcome itself. Lines are floored at 1 for the logarithm. */
export const toFiles = (rows) =>
  rows.map((r) => ({
    repo: r.repo,
    score: Number(r.score),
    lines: Math.max(1, Number(r.lines)),
    otherCommits: Number(r.commits) - Number(r.fixes),
    fixed: Number(r.fixed),
  }));

/** Files split at the pooled score quartiles; group 0 holds the lowest scores. */
export function quartileGroups(files) {
  const sorted = files.map((f) => f.score).sort((a, b) => a - b);
  const cuts = [0.25, 0.5, 0.75].map((q) => quantile(sorted, q));
  const quartileOf = (score) => cuts.filter((cut) => score > cut).length;
  return [0, 1, 2, 3].map((q) => {
    const members = files.filter((f) => quartileOf(f.score) === q);
    const scores = members.map((f) => f.score);
    return { q, n: members.length, events: members.filter((f) => f.fixed).length, low: Math.min(...scores), high: Math.max(...scores) };
  });
}

/** Odds ratios of a fix per 10 score points, per e-fold of lines and of other commits, holding
 *  the repository fixed (one indicator per repository after the first). `scoreAlone` is the
 *  score's odds ratio with only the repository held fixed, so readers see what size and churn take. */
export function fitModel(files) {
  const repos = [...new Set(files.map((f) => f.repo))].sort();
  const X = files.map((f) => [f.score / 10, Math.log(f.lines), Math.log1p(f.otherCommits), ...repos.slice(1).map((r) => (f.repo === r ? 1 : 0))]);
  const fixed = files.map((f) => f.fixed);
  const [, perTenPoints, perLines, perOtherCommits] = logistic(X, fixed);
  const [, scoreAlone] = logistic(X.map(([score, , , ...repo]) => [score, ...repo]), fixed);
  return { repos: repos.length, perTenPoints, perLines, perOtherCommits, scoreAlone };
}

const oddsRatio = ({ coef, se }) => `${Math.exp(coef).toFixed(2)} (95% CI ${Math.exp(coef - 1.96 * se).toFixed(2)}–${Math.exp(coef + 1.96 * se).toFixed(2)})`;
const rate = (g) => `${((g.events / g.n) * 100).toFixed(1)}%`;
const label = (q) => `Q${q + 1}${q === 0 ? " (lowest)" : q === 3 ? " (highest)" : ""}`;

/** The results page for outcome rows. */
export function resultsMarkdown(rows) {
  const files = toFiles(rows);
  const groups = quartileGroups(files);
  const rr = relativeRisk(groups[0], groups[3]);
  const model = fitModel(files);
  return [
    "# MergeGrade score validity study: results",
    "",
    `${files.length} files in ${model.repos} repositories, graded as of ${AS_OF.slice(0, 10)}; outcome: a commit whose message matches \`${FIX_MESSAGE.source}\` touched the file in the next ${OUTCOME_DAYS} days.`,
    "",
    "| Score quartile | Scores | Files | With a fix | Rate |",
    "|---|---|---:|---:|---:|",
    ...groups.map((g) => `| ${label(g.q)} | ${g.low.toFixed(1)}–${g.high.toFixed(1)} | ${g.n} | ${g.events} | ${rate(g)} |`),
    "",
    rr ? `Relative risk, lowest vs highest quartile: **${rr.rr.toFixed(2)}** (95% CI ${rr.low.toFixed(2)}–${rr.high.toFixed(2)}).` : "Relative risk: undefined (a quartile has no fixes).",
    "",
    "Logistic regression with repository fixed effects (odds ratios; below 1 means higher scores, fewer fixes):",
    "",
    `- score alone, per 10 points: ${oddsRatio(model.scoreAlone)}`,
    "",
    "Holding file size and activity:",
    "",
    `- per 10 points of score: ${oddsRatio(model.perTenPoints)}`,
    `- per e-fold of lines: ${oddsRatio(model.perLines)}`,
    `- per e-fold of other commits: ${oddsRatio(model.perOtherCommits)}`,
    "",
    "Other commits are counted in the same 90 days as the outcome, so this model is a strict test: a file must be both edited and fixed more than its size and activity predict.",
    "",
  ].join("\n");
}
