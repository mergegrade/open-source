// Step 16's analysis, pure: M2's total-score model refit with activity measured before grading.
// M2 held activity with commits in the same 90 days as the outcome; a reviewer cannot know those
// when the PR opens, and they share a cause with the fixes. Here activity is the commits in the 90
// days up to grading (prior.csv, from step 7), so every control is known at PR time.
import { StudyError } from "./errors.mjs";
import { auc, chiSquarePValue, logistic, logLikelihood, normalPValue, probability } from "./stats.mjs";
import { fileKey } from "./study.mjs";

const FOLDS = 5;

/** outcomes.csv joined with prior.csv, as numbers. A file missing from prior.csv is an error:
 *  dropping it silently would change the sample between M2 and this refit. */
export function toPriorFiles(outcomes, prior, fullLookback = null) {
  const priorByFile = new Map(prior.map((r) => [fileKey(r), Number(r.priorCommits)]));
  return outcomes.map((r) => {
    const priorCommits = priorByFile.get(fileKey(r));
    if (priorCommits === undefined) throw new StudyError(r.repo, `${r.path} is missing from prior.csv; run step 7 again`);
    return {
      repo: r.repo,
      score: Number(r.score),
      logLines: Math.log(Math.max(1, Number(r.lines))),
      logPrior: Math.log1p(priorCommits),
      logOther: Math.log1p(Number(r.commits) - Number(r.fixes)),
      fixed: Number(r.fixed),
      priorCommits,
      fullLookback: fullLookback ? fullLookback.has(fileKey(r)) : true,
    };
  });
}

/** Files by lookback (existed when the prior window opened, or added during it) and by whether
 *  they had any prior commit: count and fix rate. Answers whether "no prior churn" mixes new files
 *  with old, untouched ones. */
export function lookbackGroups(files) {
  const groups = [
    ["full lookback, no prior commits", (f) => f.fullLookback && f.priorCommits === 0],
    ["full lookback, 1+ prior commits", (f) => f.fullLookback && f.priorCommits > 0],
    ["added in the prior window", (f) => !f.fullLookback],
  ];
  return groups.map(([label, test]) => {
    const members = files.filter(test);
    return { label, n: members.length, fixes: members.filter((f) => f.fixed).length };
  });
}

/** Design rows: the given columns, then one indicator per repository after the first. */
function design(files, columns) {
  const repos = [...new Set(files.map((f) => f.repo))].sort();
  return files.map((f) => [...columns(f), ...repos.slice(1).map((r) => (f.repo === r ? 1 : 0))]);
}

/** Out-of-fold AUC, folds dealt in turn over the files' fixed order (as in criteria-analysis.mjs). */
export function crossValidatedAuc(files, columns) {
  const rows = design(files, columns);
  const fixed = files.map((f) => f.fixed);
  const predicted = new Array(rows.length);
  for (let fold = 0; fold < FOLDS; fold++) {
    const train = rows.map((_, i) => i).filter((i) => i % FOLDS !== fold);
    const coefficients = logistic(train.map((i) => rows[i]), train.map((i) => fixed[i]));
    rows.forEach((x, i) => {
      if (i % FOLDS === fold) predicted[i] = probability(x, coefficients);
    });
  }
  return auc(predicted, fixed);
}

const scorePer10 = (f) => f.score / 10;
export const MODELS = {
  repository: () => [],
  size: (f) => [f.logLines],
  sizePrior: (f) => [f.logLines, f.logPrior],
  sizePriorScore: (f) => [f.logLines, f.logPrior, scorePer10(f)],
};

/** The score's odds ratio per 10 points with each control set, the likelihood-ratio test of adding
 *  the score to size and prior activity, and cross-validated AUC as each block is added. */
export function priorRefit(files) {
  const fixed = files.map((f) => f.fixed);
  const effect = (columns) => logistic(design(files, columns), fixed)[1];
  const base = design(files, MODELS.sizePrior);
  const full = design(files, MODELS.sizePriorScore);
  const statistic = 2 * (logLikelihood(full, fixed, logistic(full, fixed)) - logLikelihood(base, fixed, logistic(base, fixed)));
  return {
    n: files.length,
    fixes: fixed.filter(Boolean).length,
    scoreAlone: effect((f) => [scorePer10(f)]),
    sameWindow: effect((f) => [scorePer10(f), f.logLines, f.logOther]),
    priorWindow: effect((f) => [scorePer10(f), f.logLines, f.logPrior]),
    priorNoSize: effect((f) => [scorePer10(f), f.logPrior]),
    added: { statistic, p: chiSquarePValue(statistic, 1) },
    auc: Object.fromEntries(Object.entries(MODELS).map(([name, columns]) => [name, crossValidatedAuc(files, columns)])),
  };
}

const ratio = ({ coef, se }) => `${Math.exp(coef).toFixed(2)} (${Math.exp(coef - 1.96 * se).toFixed(2)}–${Math.exp(coef + 1.96 * se).toFixed(2)}), p ${normalPValue(coef / se).toFixed(3)}`;

const rate = (g) => (g.n ? `${((g.fixes / g.n) * 100).toFixed(1)}%` : "–");

/** The full-lookback section: groups, then the same refit on files that existed for the whole window. */
function lookbackSection(groups, full) {
  return [
    "## Files with a full 90-day lookback",
    "",
    "A file added during the prior window had fewer days to collect prior commits, so its prior churn is not comparable with an old file's. lookback.csv (step 17) marks the files that existed at their path when the window opened.",
    "",
    "| Files | Count | With a fix | Rate |",
    "|---|---:|---:|---:|",
    ...groups.map((g) => `| ${g.label} | ${g.n} | ${g.fixes} | ${rate(g)} |`),
    "",
    `Refit on the ${full.n} files with a full lookback (${full.fixes} fixes):`,
    "",
    `- score per 10 points, holding log lines + log prior commits: ${ratio(full.priorWindow)}`,
    `- adding the score: likelihood-ratio χ² ${full.added.statistic.toFixed(2)} on 1 df, p ${full.added.p.toFixed(3)}`,
    `- cross-validated AUC: repository ${full.auc.repository.toFixed(3)} → + lines ${full.auc.size.toFixed(3)} → + prior commits ${full.auc.sizePrior.toFixed(3)} → + score ${full.auc.sizePriorScore.toFixed(3)}`,
    "",
  ];
}

/** The results page; `lookback` (groups and the full-lookback refit) is added when step 17 has run. */
export function priorMarkdown(r, lookback = null) {
  return [
    "# M2 refit with prior activity: results",
    "",
    `${r.n} files, ${r.fixes} with a fix commit in the 90 days after 2026-06-01 (outcome as in results.md). Activity is now the commits that touched the file in the 90 days **before** grading, which a reviewer can see when the PR opens.`,
    "",
    "Odds ratio of a fix per 10 points of total score, repository held fixed (below 1 means higher scores, fewer fixes):",
    "",
    "| Controls | Odds ratio (95% CI), p |",
    "|---|---|",
    `| none | ${ratio(r.scoreAlone)} |`,
    `| log lines + log commits in the same 90 days as the outcome (M2, published) | ${ratio(r.sameWindow)} |`,
    `| log lines + log commits in the 90 days before grading | ${ratio(r.priorWindow)} |`,
    `| log commits in the 90 days before grading only (no size) | ${ratio(r.priorNoSize)} |`,
    "",
    `Adding the score to size and prior activity: likelihood-ratio χ² ${r.added.statistic.toFixed(2)} on 1 df, p ${r.added.p.toFixed(3)}.`,
    "",
    "5-fold cross-validated AUC as blocks are added:",
    "",
    `- repository only: ${r.auc.repository.toFixed(3)}`,
    `- + log lines: ${r.auc.size.toFixed(3)}`,
    `- + log prior-90-day commits: ${r.auc.sizePrior.toFixed(3)}`,
    `- + total score: ${r.auc.sizePriorScore.toFixed(3)}`,
    "",
    ...(lookback ? lookbackSection(lookback.groups, lookback.full) : []),
  ].join("\n");
}
