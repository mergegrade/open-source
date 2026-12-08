import assert from "node:assert/strict";
import { test } from "node:test";
import { cholesky, fitLmm, invertSpd, nelderMead, tCdf, tQuantile } from "./mixed.mjs";
import { random } from "./x1.mjs";

test("cholesky and invertSpd agree with a hand-worked matrix", () => {
  const a = [[4, 2], [2, 3]];
  const l = cholesky(a);
  assert.ok(Math.abs(l[0][0] - 2) < 1e-12 && Math.abs(l[1][0] - 1) < 1e-12 && Math.abs(l[1][1] - Math.SQRT2) < 1e-12);
  const inv = invertSpd(a);
  assert.ok(Math.abs(inv[0][0] - 0.375) < 1e-12 && Math.abs(inv[0][1] + 0.25) < 1e-12 && Math.abs(inv[1][1] - 0.5) < 1e-12);
  assert.throws(() => cholesky([[1, 2], [2, 1]]), /not positive definite/);
});

test("nelderMead finds the minimum of a shifted quadratic", () => {
  const x = nelderMead(([a, b]) => (a - 3) ** 2 + 2 * (b + 1) ** 2, [0, 0]);
  assert.ok(Math.abs(x[0] - 3) < 1e-4 && Math.abs(x[1] + 1) < 1e-4, String(x));
});

test("Student t quantiles match tables", () => {
  assert.ok(Math.abs(tQuantile(0.975, 8) - 2.306) < 1e-3);
  assert.ok(Math.abs(tQuantile(0.975, 47) - 2.012) < 1e-3);
  assert.ok(Math.abs(tCdf(0, 5) - 0.5) < 1e-12);
});

/** Normal draws from the seeded generator (Box-Muller). */
function normals(seed) {
  const next = random(seed);
  return () => Math.sqrt(-2 * Math.log(next() + 1e-12)) * Math.cos(2 * Math.PI * next());
}

/** Simulated runs: tasks × 2 sides × reps, log y = mu + task + (beta + slope_task) * messy + e. */
function simulate({ tasks = 30, reps = 5, beta = 0.1, sdTask = 0.5, sdSlope = 0, sdE = 0.2, seed = 1 }) {
  const n = normals(seed);
  const rows = [];
  for (let t = 0; t < tasks; t++) {
    const u = sdTask * n();
    const s = sdSlope * n();
    for (const side of ["clean", "messy"]) for (let r = 0; r < reps; r++) {
      const m = side === "messy" ? 1 : 0;
      rows.push({ task: `T${t}`, side, logY: 12 + u + (beta + s) * m + sdE * n() });
    }
  }
  return rows;
}

const spec = (slope) => ({
  y: (r) => r.logY,
  x: (r) => [1, r.side === "messy" ? 1 : 0],
  z: (r) => (slope ? [1, r.side === "messy" ? 1 : 0] : [1]),
  group: (r) => r.task,
});

test("random-intercept fit equals the balanced closed form", () => {
  const rows = simulate({ tasks: 20, sdSlope: 0 });
  const fit = fitLmm(rows, spec(false));
  // Balanced design: the side effect is the mean within-task difference; its SE is the
  // within-task residual SD × sqrt(2 / (tasks × reps)).
  const tasks = [...new Set(rows.map((r) => r.task))];
  const mean = (xs) => xs.reduce((s, x) => s + x, 0) / xs.length;
  const diff = mean(tasks.map((t) => mean(rows.filter((r) => r.task === t && r.side === "messy").map((r) => r.logY)) - mean(rows.filter((r) => r.task === t && r.side === "clean").map((r) => r.logY))));
  assert.ok(Math.abs(fit.beta[1] - diff) < 1e-8, `${fit.beta[1]} vs ${diff}`);
  // Residual variance: pooled within-cell variance plus the side × task interaction, as a
  // random-intercept model leaves it in the residual; check against the ANOVA residual mean square.
  let ss = 0;
  for (const t of tasks) {
    const tr = rows.filter((r) => r.task === t);
    const tm = mean(tr.map((r) => r.logY));
    for (const side of ["clean", "messy"]) {
      const sm = mean(rows.filter((r) => r.side === side).map((r) => r.logY));
      const gm = mean(rows.map((r) => r.logY));
      for (const r of tr.filter((x) => x.side === side)) ss += (r.logY - tm - sm + gm) ** 2;
    }
  }
  const ms = ss / (rows.length - tasks.length - 1);
  assert.ok(Math.abs(fit.sigma2 - ms) / ms < 1e-4, `${fit.sigma2} vs ${ms}`);
  assert.ok(Math.abs(fit.se[1] - Math.sqrt((2 * ms) / (rows.length / 2))) < 1e-6);
});

test("random-slope fit recovers the effect and the between-task SD of the slope", () => {
  const rows = simulate({ tasks: 60, reps: 5, beta: 0.1, sdSlope: 0.15, sdE: 0.2, seed: 7 });
  const fit = fitLmm(rows, spec(true));
  assert.ok(Math.abs(fit.beta[1] - 0.1) < 0.06, String(fit.beta[1]));
  const sdSlope = Math.sqrt(fit.randomCov[1][1]);
  assert.ok(sdSlope > 0.08 && sdSlope < 0.25, String(sdSlope));
  assert.ok(Math.abs(Math.sqrt(fit.sigma2) - 0.2) < 0.03, String(fit.sigma2));
  // The slope variance widens the SE beyond the intercept-only model's.
  assert.ok(fit.se[1] > fitLmm(rows, spec(false)).se[1]);
});

test("95% intervals of the random-slope fit cover the true effect about 95% of the time", () => {
  let covered = 0;
  const sims = 40;
  for (let s = 0; s < sims; s++) {
    const rows = simulate({ tasks: 24, reps: 5, beta: -0.05, sdSlope: 0.12, sdE: 0.19, seed: 100 + s });
    const fit = fitLmm(rows, spec(true));
    const half = tQuantile(0.975, 23) * fit.se[1];
    if (Math.abs(fit.beta[1] + 0.05) <= half) covered++;
  }
  assert.ok(covered >= 34, `${covered}/${sims}`);
});
