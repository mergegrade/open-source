// The statistics behind step 5, pure: quantiles, the relative risk with its 95% interval, and
// logistic regression fitted by Newton's method (iteratively reweighted least squares).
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
