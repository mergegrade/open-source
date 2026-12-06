// node --test stats.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";
import { invert, logistic, quantile, relativeRisk, solve } from "./stats.mjs";

test("quantile interpolates between neighbours", () => {
  assert.equal(quantile([1, 2, 3, 4], 0.5), 2.5);
  assert.equal(quantile([], 0.5), null);
});

test("relative risk and its interval", () => {
  const r = relativeRisk({ events: 30, n: 100 }, { events: 10, n: 100 });
  assert.ok(Math.abs(r.rr - 3) < 1e-9);
  assert.ok(r.low > 1.5 && r.low < 1.6 && r.high > 5.7 && r.high < 5.9);
  assert.equal(relativeRisk({ events: 3, n: 10 }, { events: 0, n: 10 }), null);
});

test("solve and invert", () => {
  assert.deepEqual(solve([[2, 0], [0, 4]], [2, 8]), [1, 2]);
  assert.deepEqual(invert([[2, 0], [0, 4]]), [[0.5, 0], [0, 0.25]]);
  assert.throws(() => solve([[1, 1], [1, 1]], [1, 2]), /singular/);
});

test("logistic regression recovers a known slope", () => {
  // y = 1 with probability 1 / (1 + e^-(x - 1)), laid out exactly by frequency.
  const X = [];
  const y = [];
  for (let x = -2; x <= 4; x++) {
    const p = 1 / (1 + Math.exp(-(x - 1)));
    const ones = Math.round(p * 1000);
    for (let i = 0; i < 1000; i++) {
      X.push([x]);
      y.push(i < ones ? 1 : 0);
    }
  }
  const [b0, b1] = logistic(X, y);
  assert.ok(Math.abs(b0.coef + 1) < 0.02, `intercept ${b0.coef}`);
  assert.ok(Math.abs(b1.coef - 1) < 0.02, `slope ${b1.coef}`);
  assert.ok(b1.se > 0 && b1.se < 0.05);
});
