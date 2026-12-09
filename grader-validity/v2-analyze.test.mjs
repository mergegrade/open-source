import assert from "node:assert/strict";
import { test } from "node:test";
import { clusteredOls, primary } from "./v2-analyze.mjs";
import { rng } from "./sample.mjs";

test("primary shares and verdict", () => {
  const ps = Array.from({ length: 60 }, (_, i) => ({ commit: `c${i}`, refactor: { delta: i % 10 < 8 ? 2 : -1 }, control: { delta: i % 10 < 4 ? 1 : -1 } }));
  const r = primary(ps, rng(1));
  assert.equal(r.refactorShare, 0.8);
  assert.equal(r.controlShare, 0.4);
  assert.equal(r.verdict, "pass");
});

test("clustered OLS recovers a group effect", () => {
  const rows = Array.from({ length: 80 }, (_, i) => ({ commit: `c${i >> 1}`, refactor: i % 2, logLines: (i % 7) / 10, churn: (i % 5) / 10, python: i % 3 === 0 ? 1 : 0, delta: 3 * (i % 2) + ((i * 37) % 11) / 10 }));
  const r = clusteredOls(rows);
  assert.ok(Math.abs(r.coef - 3) < 0.5);
  assert.ok(r.se > 0);
});
