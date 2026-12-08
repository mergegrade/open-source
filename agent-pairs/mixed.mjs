// A linear mixed model for X1's main analysis, fitted by REML: y = Xβ + Z b + e with one random
// effect vector b per group (task), b ~ N(0, σ² ΛΛᵀ), e ~ N(0, σ² I). Groups are small (10 runs
// per task), so every matrix here is tiny and plain arrays are enough. Pure functions, no I/O.
import { StudyError } from "./errors.mjs";

// ---------- small linear algebra ----------

/** Lower-triangular L with A = L Lᵀ, for a symmetric positive-definite A. */
export function cholesky(a) {
  const n = a.length;
  const l = a.map(() => new Array(n).fill(0));
  for (let i = 0; i < n; i++) {
    for (let j = 0; j <= i; j++) {
      let s = a[i][j];
      for (let k = 0; k < j; k++) s -= l[i][k] * l[j][k];
      if (i === j) {
        if (!(s > 0)) throw new StudyError("mixed model", "matrix is not positive definite");
        l[i][i] = Math.sqrt(s);
      } else l[i][j] = s / l[j][j];
    }
  }
  return l;
}

/** Solve A x = b (A symmetric positive definite) given A's Cholesky factor; b is a vector. */
function cholSolve(l, b) {
  const n = l.length;
  const y = new Array(n);
  for (let i = 0; i < n; i++) {
    let s = b[i];
    for (let k = 0; k < i; k++) s -= l[i][k] * y[k];
    y[i] = s / l[i][i];
  }
  const x = new Array(n);
  for (let i = n - 1; i >= 0; i--) {
    let s = y[i];
    for (let k = i + 1; k < n; k++) s -= l[k][i] * x[k];
    x[i] = s / l[i][i];
  }
  return x;
}

const logDet = (l) => 2 * l.reduce((s, row, i) => s + Math.log(row[i]), 0);
const columns = (m, cols) => cols.map((j) => m.map((row) => row[j]));
const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);

/** Inverse of a symmetric positive-definite matrix. */
export function invertSpd(a) {
  const l = cholesky(a);
  return a.map((_, j) => cholSolve(l, a.map((__, i) => (i === j ? 1 : 0)))).map((col, j, all) => all.map((c) => c[j]));
}

// ---------- optimisation ----------

/** Nelder-Mead minimisation of f from x0; returns the best point found. */
export function nelderMead(f, x0, { step = 0.5, iterations = 2000, tolerance = 1e-10 } = {}) {
  const n = x0.length;
  let simplex = [x0, ...x0.map((_, i) => x0.map((v, j) => (i === j ? v + step : v)))].map((x) => ({ x, f: f(x) }));
  for (let it = 0; it < iterations; it++) {
    simplex.sort((a, b) => a.f - b.f);
    if (Math.abs(simplex[n].f - simplex[0].f) < tolerance) break;
    const centroid = x0.map((_, j) => simplex.slice(0, n).reduce((s, p) => s + p.x[j], 0) / n);
    const along = (t) => centroid.map((c, j) => c + t * (simplex[n].x[j] - c));
    const r = { x: along(-1) };
    r.f = f(r.x);
    if (r.f < simplex[0].f) {
      const e = { x: along(-2) };
      e.f = f(e.x);
      simplex[n] = e.f < r.f ? e : r;
    } else if (r.f < simplex[n - 1].f) simplex[n] = r;
    else {
      const c = { x: along(r.f < simplex[n].f ? -0.5 : 0.5) };
      c.f = f(c.x);
      if (c.f < Math.min(r.f, simplex[n].f)) simplex[n] = c;
      else simplex = simplex.map((p, i) => (i === 0 ? p : { x: p.x.map((v, j) => simplex[0].x[j] + 0.5 * (v - simplex[0].x[j])), f: NaN })).map((p) => (Number.isNaN(p.f) ? { ...p, f: f(p.x) } : p));
    }
  }
  simplex.sort((a, b) => a.f - b.f);
  return simplex[0].x;
}

// ---------- Student t ----------

function logGamma(x) {
  const g = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
  let y = x;
  const t = x + 5.5 - (x + 0.5) * Math.log(x + 5.5);
  const s = g.reduce((acc, c) => acc + c / ++y, 1.000000000190015);
  return -t + Math.log((2.5066282746310005 * s) / x);
}

/** Regularised incomplete beta I_x(a, b), by its continued fraction. */
function incompleteBeta(x, a, b) {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  if (x > (a + 1) / (a + b + 2)) return 1 - incompleteBeta(1 - x, b, a);
  const front = Math.exp(logGamma(a + b) - logGamma(a) - logGamma(b) + a * Math.log(x) + b * Math.log(1 - x)) / a;
  let c = 1, d = 1 - ((a + b) * x) / (a + 1), f;
  d = 1 / (Math.abs(d) < 1e-300 ? 1e-300 : d);
  f = d;
  for (let m = 1; m <= 300; m++) {
    for (const num of [(m * (b - m) * x) / ((a + 2 * m - 1) * (a + 2 * m)), -((a + m) * (a + b + m) * x) / ((a + 2 * m) * (a + 2 * m + 1))]) {
      d = 1 + num * d;
      d = 1 / (Math.abs(d) < 1e-300 ? 1e-300 : d);
      c = 1 + num / c;
      if (Math.abs(c) < 1e-300) c = 1e-300;
      f *= c * d;
    }
    if (Math.abs(c * d - 1) < 1e-14) break;
  }
  return front * f;
}

/** P(T ≤ t) for Student's t with df degrees of freedom. */
export function tCdf(t, df) {
  const tail = 0.5 * incompleteBeta(df / (df + t * t), df / 2, 0.5);
  return t >= 0 ? 1 - tail : tail;
}

/** The q quantile of Student's t, by bisection. */
export function tQuantile(q, df) {
  let lo = -1000, hi = 1000;
  for (let i = 0; i < 200; i++) {
    const mid = (lo + hi) / 2;
    if (tCdf(mid, df) < q) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
}

// ---------- the model ----------

/** Λ (lower triangular, q×q) from the free parameters θ, row by row. */
function lambdaOf(theta, q) {
  const l = Array.from({ length: q }, () => new Array(q).fill(0));
  let k = 0;
  for (let i = 0; i < q; i++) for (let j = 0; j <= i; j++) l[i][j] = theta[k++];
  return l;
}

/** Per-group pieces for θ: the Cholesky factor of H = Z ΛΛᵀ Zᵀ + I. */
function groupFactor(z, lambda) {
  const zl = z.map((row) => lambda[0].map((_, j) => row.reduce((s, v, k) => s + v * lambda[k][j], 0)));
  const h = zl.map((a, i) => zl.map((b, j) => dot(a, b) + (i === j ? 1 : 0)));
  return cholesky(h);
}

function reml(groups, theta, q, p) {
  const lambda = lambdaOf(theta, q);
  const xtx = Array.from({ length: p }, () => new Array(p).fill(0));
  const xty = new Array(p).fill(0);
  let logDetH = 0;
  const pieces = groups.map((g) => {
    const l = groupFactor(g.z, lambda);
    logDetH += logDet(l);
    const hx = columns(g.x, [...Array(p).keys()]).map((col) => cholSolve(l, col)); // p vectors H⁻¹ x_j
    const hy = cholSolve(l, g.y);
    for (let a = 0; a < p; a++) {
      xty[a] += dot(hx[a], g.y);
      for (let b = 0; b < p; b++) xtx[a][b] += dot(hx[a], g.x.map((row) => row[b]));
    }
    return { g, hx, hy };
  });
  const lx = cholesky(xtx);
  const beta = cholSolve(lx, xty);
  // Q = Σ (y - Xβ)ᵀ H⁻¹ (y - Xβ) = Σ yᵀH⁻¹y - βᵀ(XᵀH⁻¹y)
  const yhy = pieces.reduce((s, { g, hy }) => s + dot(g.y, hy), 0);
  const quad = yhy - dot(beta, xty);
  const n = groups.reduce((s, g) => s + g.y.length, 0);
  const objective = logDetH + logDet(lx) + (n - p) * Math.log(quad);
  return { objective, beta, xtx, sigma2: quad / (n - p), n, lambda };
}

/** Fit by REML. `rows` are objects; `y(row)` the outcome, `x(row)` the fixed-effect row (with
 *  the intercept), `z(row)` the random-effect row, `group(row)` the group key. Returns the fixed
 *  effects with standard errors, the residual variance and the random-effect covariance. */
export function fitLmm(rows, { y, x, z, group }) {
  const keys = [...new Set(rows.map(group))];
  const groups = keys.map((k) => {
    const r = rows.filter((row) => group(row) === k);
    return { key: k, y: r.map(y), x: r.map(x), z: r.map(z) };
  });
  const p = groups[0].x[0].length;
  const q = groups[0].z[0].length;
  const free = (q * (q + 1)) / 2;
  const start = Array.from({ length: free }, (_, k) => (isDiagonal(k) ? 0.5 : 0));
  const safe = (theta) => {
    try {
      return reml(groups, theta, q, p).objective;
    } catch (err) {
      if (err instanceof StudyError) return Infinity;
      throw err;
    }
  };
  let theta = nelderMead(safe, start);
  theta = nelderMead(safe, theta, { step: 0.1 });
  const fit = reml(groups, theta, q, p);
  const cov = invertSpd(fit.xtx).map((row) => row.map((v) => v * fit.sigma2));
  const ll = fit.lambda;
  const g = ll.map((a) => ll.map((b) => dot(a, b) * fit.sigma2));
  return { beta: fit.beta, se: fit.beta.map((_, i) => Math.sqrt(cov[i][i])), cov, sigma2: fit.sigma2, randomCov: g, groups: groups.length, n: fit.n, remlObjective: fit.objective };

  function isDiagonal(k) {
    let idx = 0;
    for (let i = 0; i < q; i++) for (let j = 0; j <= i; j++) if (idx++ === k) return i === j;
    return false;
  }
}
