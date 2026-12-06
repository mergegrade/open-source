// M2b's analysis, pure: does any rubric criterion predict a defect fix beyond file size and prior
// activity? One logistic model per criterion (Holm-adjusted), a nested comparison of all criteria
// together against size and activity alone, and three sensitivity checks.
import { HYPOTHESES, STUDIED } from "./criteria.mjs";
import { StudyError } from "./errors.mjs";
import { auc, chiSquarePValue, holm, logistic, logLikelihood, normalPValue, probability } from "./stats.mjs";

const FOLDS = 5;
/** Fewer files or fixes than this leave a criterion's subset too thin to fit: the IRLS fit then
 *  separates and the odds ratio runs off to 0 or infinity, so the table shows a dash instead. */
const MIN_FILES = 100;
const MIN_FIXES = 20;
const MIN_CONFIDENCE = 0.5;
const PYTHON = /\.py$/;

const numberOrNull = (v) => (v === "" || v === undefined || v === null ? null : Number(v));

/** Joined rows as numbers. A criterion the rubric did not judge for a file is null, not zero. */
export const toCriteriaFiles = (rows) =>
  rows.map((r) => ({
    repo: r.repo,
    python: PYTHON.test(r.path),
    fixed: Number(r.fixed),
    logLines: Math.log(Math.max(1, Number(r.lines))),
    logPrior: Math.log1p(Number(r.priorCommits)),
    logOther: Math.log1p(Number(r.commits) - Number(r.fixes)),
    criteria: Object.fromEntries(STUDIED.map((c) => [c, numberOrNull(r[c])])),
    confidence: Object.fromEntries(STUDIED.map((c) => [c, numberOrNull(r[`${c}_conf`])])),
  }));

/** Design rows: the given columns, then one indicator per repository after the first. */
function design(files, columns) {
  const repos = [...new Set(files.map((f) => f.repo))].sort();
  return files.map((f) => [...columns(f), ...repos.slice(1).map((r) => (f.repo === r ? 1 : 0))]);
}

/** The first predictor's odds ratio with its interval and Wald p-value, or null when the model
 *  cannot be fitted (too few files, or the criterion is constant in this subset). */
function firstEffect(files, columns) {
  const fixes = files.filter((f) => f.fixed).length;
  if (files.length < MIN_FILES || fixes < MIN_FIXES || files.length - fixes < MIN_FIXES) return null;
  try {
    const [, effect] = logistic(design(files, columns), files.map((f) => f.fixed));
    return { n: files.length, or: Math.exp(effect.coef), low: Math.exp(effect.coef - 1.96 * effect.se), high: Math.exp(effect.coef + 1.96 * effect.se), p: normalPValue(effect.coef / effect.se) };
  } catch (err) {
    if (err instanceof StudyError) return null;
    throw err;
  }
}

const judged = (c) => (f) => f.criteria[c] !== null;
const sizeAndPrior = (c) => (f) => [f.criteria[c], f.logLines, f.logPrior];

/** Per criterion: the main model and its sensitivity checks, with Holm-adjusted p-values. */
export function criterionEffects(files) {
  const effects = STUDIED.map((c) => {
    const rows = files.filter(judged(c));
    return {
      criterion: c,
      hypothesis: HYPOTHESES.includes(c),
      main: firstEffect(rows, sizeAndPrior(c)),
      sameWindow: firstEffect(rows, (f) => [f.criteria[c], f.logLines, f.logOther]),
      confident: firstEffect(rows.filter((f) => (f.confidence[c] ?? 1) >= MIN_CONFIDENCE), sizeAndPrior(c)),
      javascript: firstEffect(rows.filter((f) => !f.python), sizeAndPrior(c)),
      python: firstEffect(rows.filter((f) => f.python), sizeAndPrior(c)),
    };
  });
  const adjusted = holm(effects.map((e) => e.main?.p ?? 1));
  return effects.map((e, i) => ({ ...e, holmP: e.main ? adjusted[i] : null }));
}

/** Out-of-fold predictions of a model, the folds dealt in turn over the files' fixed order. */
function crossValidatedAuc(rows, fixed) {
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

/** Size and prior activity alone against the same plus every studied criterion, on the files that
 *  have all of them: likelihood-ratio test and 5-fold cross-validated AUC. */
export function addedValue(files) {
  try {
    return compareModels(files);
  } catch (err) {
    if (err instanceof StudyError) return null;
    throw err;
  }
}

function compareModels(files) {
  const complete = files.filter((f) => STUDIED.every((c) => f.criteria[c] !== null));
  const fixed = complete.map((f) => f.fixed);
  const base = design(complete, (f) => [f.logLines, f.logPrior]);
  const full = design(complete, (f) => [f.logLines, f.logPrior, ...STUDIED.map((c) => f.criteria[c])]);
  const statistic = 2 * (logLikelihood(full, fixed, logistic(full, fixed)) - logLikelihood(base, fixed, logistic(base, fixed)));
  return { n: complete.length, statistic, df: STUDIED.length, p: chiSquarePValue(statistic, STUDIED.length), baseAuc: crossValidatedAuc(base, fixed), fullAuc: crossValidatedAuc(full, fixed) };
}

/** The mean of the studied criteria a file has: the total score without its size criterion. */
export const meanWithoutLength = (f) => {
  const values = STUDIED.map((c) => f.criteria[c]).filter((v) => v !== null);
  return values.reduce((a, b) => a + b, 0) / values.length;
};

export function compositeEffect(files) {
  return firstEffect(files, (f) => [meanWithoutLength(f), f.logLines, f.logPrior]);
}

const cell = (e) => (e ? `${e.or.toFixed(2)} (${e.low.toFixed(2)}–${e.high.toFixed(2)})` : "–");
const pValue = (p) => (p === null || p === undefined ? "–" : p < 0.001 ? "<0.001" : p.toFixed(3));

/** The results page for joined rows. */
export function criteriaMarkdown(rows, counts) {
  const files = toCriteriaFiles(rows);
  const effects = criterionEffects(files);
  const value = addedValue(files);
  const composite = compositeEffect(files);
  return [
    "# MergeGrade criteria validity study (M2b): results",
    "",
    `${files.length} of ${counts.outcomes} files have cached criterion judgments and prior activity (${counts.criteria} with judgments). Outcome as in results.md: a fix commit touched the file in the 90 days after 2026-06-01.`,
    "",
    "Odds ratio of a fix per criterion point (1–5), holding log lines, log prior-90-day commits and the repository. **Below 1 means files that score higher on the criterion get fixed less.** Hypotheses (named before analysis) are marked ★; p-values are Holm-adjusted over the nine criteria.",
    "",
    "| Criterion | Files | Odds ratio (95% CI) | p | Holm p | Same-window control | Confidence ≥ 0.5 | JS/TS | Python |",
    "|---|---:|---|---:|---:|---|---|---|---|",
    ...effects.map((e) => `| ${e.hypothesis ? "★ " : ""}${e.criterion} | ${e.main?.n ?? 0} | ${cell(e.main)} | ${pValue(e.main?.p)} | ${pValue(e.holmP)} | ${cell(e.sameWindow)} | ${cell(e.confident)} | ${cell(e.javascript)} | ${cell(e.python)} |`),
    "",
    `A dash means the subset had fewer than ${MIN_FILES} files or ${MIN_FIXES} fixes (or non-fixes) to fit. Most judgments carry a confidence below 0.5, so that column is thin; unchecked_casts is counted by rule and has no confidence.`,
    "",
    `Mean of the nine criteria (the score without file length), same controls: ${cell(composite)}, p ${pValue(composite?.p)}.`,
    "",
    value
      ? `All nine criteria together against size and prior activity alone (${value.n} files with every criterion): likelihood-ratio χ² ${value.statistic.toFixed(1)} on ${value.df} df, p ${pValue(value.p)}; 5-fold cross-validated AUC ${value.baseAuc.toFixed(3)} → ${value.fullAuc.toFixed(3)}.`
      : "All nine criteria together: the model could not be fitted (two criteria move together exactly in these files).",
    "",
  ].join("\n");
}
