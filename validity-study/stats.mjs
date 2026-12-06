// The statistics behind step 5, pure and tested in stats.test.mjs: quartiles, the relative risk
// with its 95% interval, and logistic regression fitted by iteratively reweighted least squares.

/** The value at quantile q (0-1) of sorted numbers, interpolating between neighbours. */
export function quantile(sorted, q) {
  if (!sorted.length) return null;
  const at = (sorted.length - 1) * q;
  const lo = Math.floor(at);
  const hi = Math.ceil(at);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (at - lo);
}

/** Risk in `exposed` over risk in `baseline` (each {events, n}), with the 95% interval from the
 *  log method. Null when either group has no events, where the ratio is undefined. */
export function relativeRisk(exposed, baseline) {
  if (!exposed.events || !baseline.events) return null;
  const rr = exposed.events / exposed.n / (baseline.events / baseline.n);
  const se = Math.sqrt(1 / exposed.events - 1 / exposed.n + 1 / baseline.events - 1 / baseline.n);
  return { rr, low: rr * Math.exp(-1.96 * se), high: rr * Math.exp(1.96 * se) };
}

/** Solves A x = b by Gaussian elimination with partial pivoting; A is square. */
export function solve(A, b) {
  const n = b.length;
  const m = A.map((row, i) => [...row, b[i]]);
  for (let c = 0; c < n; c++) {
    let p = c;
    for (let r = c + 1; r < n; r++) if (Math.abs(m[r][c]) > Math.abs(m[p][c])) p = r;
    if (Math.abs(m[p][c]) < 1e-12) throw new Error("singular matrix: a predictor is constant or duplicated");
    [m[c], m[p]] = [m[p], m[c]];
    for (let r = 0; r < n; r++) {
      if (r === c) continue;
      const f = m[r][c] / m[c][c];
      for (let k = c; k <= n; k++) m[r][k] -= f * m[c][k];
    }
  }
  return m.map((row, i) => row[n] / row[i]);
}

/** Inverts a square matrix (for the coefficients' standard errors): column j solves A x = e_j. */
export function invert(A) {
  const columns = A.map((_, j) => solve(A, A.map((__, i) => (i === j ? 1 : 0))));
  return A.map((_, i) => columns.map((col) => col[i]));
}

/** Logistic regression of y (0/1) on X (rows of predictors; an intercept is added). Returns each
 *  coefficient with its standard error, intercept first. */
export function logistic(X, y, iterations = 25) {
  const rows = X.map((x) => [1, ...x]);
  const k = rows[0].length;
  let beta = new Array(k).fill(0);
  let info = null;
  for (let it = 0; it < iterations; it++) {
    info = Array.from({ length: k }, () => new Array(k).fill(0));
    const grad = new Array(k).fill(0);
    rows.forEach((x, i) => {
      const p = 1 / (1 + Math.exp(-x.reduce((s, v, j) => s + v * beta[j], 0)));
      const w = Math.max(p * (1 - p), 1e-9);
      for (let a = 0; a < k; a++) {
        grad[a] += (y[i] - p) * x[a];
        for (let b = 0; b < k; b++) info[a][b] += w * x[a] * x[b];
      }
    });
    const step = solve(info, grad);
    beta = beta.map((v, j) => v + step[j]);
    if (Math.max(...step.map(Math.abs)) < 1e-8) break;
  }
  const cov = invert(info);
  return beta.map((b, j) => ({ coef: b, se: Math.sqrt(cov[j][j]) }));
}
