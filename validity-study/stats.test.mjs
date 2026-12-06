// node --test stats.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";
import { auc, chiSquarePValue, holm, invert, logistic, logLikelihood, normalPValue, probability, quantile, relativeRisk, solve } from "./stats.mjs";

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

test("AUC, p-values and Holm", () => {
  assert.equal(auc([0.1, 0.4, 0.35, 0.8], [0, 0, 1, 1]), 0.75);
  assert.equal(auc([1, 2], [1, 1]), null);
  assert.ok(Math.abs(normalPValue(1.96) - 0.05) < 1e-3);
  assert.ok(Math.abs(chiSquarePValue(3.841, 1) - 0.05) < 1e-3);
  assert.ok(Math.abs(chiSquarePValue(16.919, 9) - 0.05) < 1e-3);
  assert.ok(Math.abs(chiSquarePValue(2, 9) - 0.991) < 1e-3);
  assert.deepEqual(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06]);
});

test("log-likelihood and fitted probability", () => {
  const coefficients = [{ coef: 0 }, { coef: 0 }];
  assert.equal(probability([5], coefficients), 0.5);
  assert.ok(Math.abs(logLikelihood([[1], [2]], [1, 0], coefficients) - 2 * Math.log(0.5)) < 1e-12);
});
