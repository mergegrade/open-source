// The statistics behind steps 5 and 9, pure: quantiles, the relative risk with its 95% interval,
// logistic regression fitted by Newton's method, and the tests and measures built on it.
import { StudyError } from "./errors.mjs";

/** The value at quantile q (0 to 1) of ascending numbers, interpolating between neighbours. */
export function quantile(ascending, q) {
  if (ascending.length === 0) return null;
  const position = (ascending.length - 1) * q;
  const below = Math.floor(position);
  const above = Math.ceil(position);
  return ascending[below] + (ascending[above] - ascending[below]) * (position - below);
}

/** Risk in `exposed` over risk in `baseline` (each {events, n}), with the 95% interval of the log
 *  method. Null when either group has no events: the ratio is then undefined, not zero. */
export function relativeRisk(exposed, baseline) {
  if (!exposed.events || !baseline.events) return null;
  const ratio = exposed.events / exposed.n / (baseline.events / baseline.n);
  const logSe = Math.sqrt(1 / exposed.events - 1 / exposed.n + 1 / baseline.events - 1 / baseline.n);
  return { rr: ratio, low: ratio * Math.exp(-1.96 * logSe), high: ratio * Math.exp(1.96 * logSe) };
}

/** x with matrix · x = rhs, by Gauss-Jordan elimination with partial pivoting. A singular matrix
 *  means a predictor is constant or a copy of another, so the model cannot be fitted. */
export function solve(matrix, rhs) {
  const size = rhs.length;
  const rows = matrix.map((row, i) => [...row, rhs[i]]);
  for (let col = 0; col < size; col++) {
    let pivot = col;
    for (let r = col + 1; r < size; r++) if (Math.abs(rows[r][col]) > Math.abs(rows[pivot][col])) pivot = r;
    if (Math.abs(rows[pivot][col]) < 1e-12) throw new StudyError("analysis", "singular matrix: a predictor is constant or duplicated");
    [rows[col], rows[pivot]] = [rows[pivot], rows[col]];
    for (let r = 0; r < size; r++) {
      if (r === col) continue;
      const factor = rows[r][col] / rows[col][col];
      for (let k = col; k <= size; k++) rows[r][k] -= factor * rows[col][k];
    }
  }
  return rows.map((row, i) => row[size] / row[i]);
}

/** The inverse of a square matrix: its column j solves matrix · x = e_j. */
export function invert(matrix) {
  const columns = matrix.map((_, j) => solve(matrix, matrix.map((__, i) => (i === j ? 1 : 0))));
  return matrix.map((_, i) => columns.map((column) => column[i]));
}

const sigmoid = (z) => 1 / (1 + Math.exp(-z));

/** One Newton step's pieces at `beta`: the score (gradient of the log-likelihood) and the Fisher
 *  information. Weights are floored so a perfectly separated point cannot zero the information. */
function scoreAndInformation(design, outcomes, beta) {
  const k = beta.length;
  const gradient = new Array(k).fill(0);
  const information = Array.from({ length: k }, () => new Array(k).fill(0));
  design.forEach((x, i) => {
    const p = sigmoid(x.reduce((sum, v, j) => sum + v * beta[j], 0));
    const weight = Math.max(p * (1 - p), 1e-9);
    for (let a = 0; a < k; a++) {
      gradient[a] += (outcomes[i] - p) * x[a];
      for (let b = 0; b < k; b++) information[a][b] += weight * x[a] * x[b];
    }
  });
  return { gradient, information };
}

/** Logistic regression of 0/1 outcomes on predictor rows (an intercept is added first). Returns
 *  each coefficient with its standard error, intercept first. */
export function logistic(predictors, outcomes, maxSteps = 25) {
  const design = predictors.map((x) => [1, ...x]);
  let beta = new Array(design[0].length).fill(0);
  let information = null;
  for (let step = 0; step < maxSteps; step++) {
    const fit = scoreAndInformation(design, outcomes, beta);
    information = fit.information;
    const move = solve(information, fit.gradient);
    beta = beta.map((b, j) => b + move[j]);
    if (Math.max(...move.map(Math.abs)) < 1e-8) break;
  }
  const covariance = invert(information);
  return beta.map((coef, j) => ({ coef, se: Math.sqrt(covariance[j][j]) }));
}

/** The log-likelihood of 0/1 outcomes under coefficients from `logistic` (intercept first). */
export function logLikelihood(predictors, outcomes, coefficients) {
  return predictors.reduce((sum, x, i) => {
    const p = probability(x, coefficients);
    return sum + (outcomes[i] ? Math.log(p) : Math.log(1 - p));
  }, 0);
}

/** The fitted probability for one predictor row, clamped away from 0 and 1 for the logarithm. */
export function probability(x, coefficients) {
  const z = coefficients[0].coef + x.reduce((sum, v, j) => sum + v * coefficients[j + 1].coef, 0);
  return Math.min(1 - 1e-12, Math.max(1e-12, sigmoid(z)));
}

/** Area under the ROC curve: the chance a random positive outranks a random negative (ties half). */
export function auc(scores, labels) {
  const ranked = scores.map((s, i) => ({ s, y: labels[i] })).sort((a, b) => a.s - b.s);
  let rankSum = 0;
  for (let i = 0; i < ranked.length; ) {
    let j = i;
    while (j < ranked.length && ranked[j].s === ranked[i].s) j++;
    const averageRank = (i + 1 + j) / 2;
    for (let k = i; k < j; k++) if (ranked[k].y) rankSum += averageRank;
    i = j;
  }
  const positives = labels.filter(Boolean).length;
  const negatives = labels.length - positives;
  if (!positives || !negatives) return null;
  return (rankSum - (positives * (positives + 1)) / 2) / (positives * negatives);
}

/** Two-sided p-value of a z statistic (normal tail via the Abramowitz–Stegun erfc, |error| < 1.5e-7). */
export function normalPValue(z) {
  const t = 1 / (1 + 0.3275911 * (Math.abs(z) / Math.SQRT2));
  const poly = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429))));
  return Math.min(1, poly * Math.exp(-(z * z) / 2));
}

/** Upper tail of the chi-square distribution: the p-value of a likelihood-ratio test with `df`
 *  degrees of freedom. Uses the regularized gamma function (series below a+1, continued fraction above). */
export function chiSquarePValue(statistic, df) {
  if (statistic <= 0) return 1;
  const a = df / 2;
  const x = statistic / 2;
  const logPrefix = a * Math.log(x) - x - logGamma(a);
  if (x < a + 1) {
    let term = 1 / a;
    let sum = term;
    for (let n = 1; n < 500 && Math.abs(term) > Math.abs(sum) * 1e-14; n++) sum += term *= x / (a + n);
    return 1 - sum * Math.exp(logPrefix);
  }
  let b = x + 1 - a;
  let c = 1 / 1e-300;
  let d = 1 / b;
  let h = d;
  for (let n = 1; n < 500; n++) {
    const an = -n * (n - a);
    b += 2;
    d = 1 / (an * d + b || 1e-300);
    c = b + an / c || 1e-300;
    h *= d * c;
    if (Math.abs(d * c - 1) < 1e-14) break;
  }
  return h * Math.exp(logPrefix);
}

/** ln Γ(x) for x > 0 by the Lanczos approximation (g = 7, nine terms). */
function logGamma(x) {
  const g = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
  if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - logGamma(1 - x);
  const shifted = x - 1;
  let sum = g[0];
  for (let i = 1; i < 9; i++) sum += g[i] / (shifted + i);
  const t = shifted + 7.5;
  return 0.5 * Math.log(2 * Math.PI) + (shifted + 0.5) * Math.log(t) - t + Math.log(sum);
}

/** Holm's step-down adjustment of p-values, returned in the input order. */
export function holm(pValues) {
  const order = pValues.map((p, i) => ({ p, i })).sort((a, b) => a.p - b.p);
  const adjusted = new Array(pValues.length);
  let running = 0;
  order.forEach(({ p, i }, rank) => {
    running = Math.max(running, Math.min(1, p * (pValues.length - rank)));
    adjusted[i] = running;
  });
  return adjusted;
}
