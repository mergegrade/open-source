import assert from "node:assert/strict";
import { test } from "node:test";
import { analyse, icc1, t975 } from "./v1-analyze.mjs";

test("t quantile is close to tables", () => {
  assert.ok(Math.abs(t975(19) - 2.093) < 0.005);
  assert.ok(Math.abs(t975(99) - 1.984) < 0.002);
});

test("ICC is 1 with identical retests and lower with noise", () => {
  assert.equal(icc1([[1, 1], [5, 5], [9, 9]]), 1);
  assert.ok(icc1([[1, 3], [5, 3], [9, 7]]) < 1);
});

test("analyse computes deltas against the mean of five originals", () => {
  const crit = (v) => ({ error_handling: v, analysability: v, cohesion: v, testability: v, naming: v, comments: v, dead_code: v, types: v });
  const scores = [];
  for (let f = 0; f < 20; f++) {
    for (let rep = 0; rep < 5; rep++) scores.push({ id: `f${f}`, kind: "O", rep, status: "scored", score: 50 + f, criteria: crit(4) });
    scores.push({ id: `f${f}`, kind: "I1", rep: 0, status: "scored", score: 50 + f, criteria: crit(4) });
    scores.push({ id: `f${f}`, kind: "D1", rep: 0, status: "scored", score: 45 + f, criteria: { ...crit(4), naming: 2 } });
  }
  const r = analyse(scores);
  assert.equal(r.retest.icc, 1);
  assert.equal(r.invariance.pass, true);
  const d1 = r.rules.find((x) => x.kind === "D1");
  assert.equal(d1.verdict, "pass");
  assert.equal(d1.largestDrop, "naming");
  assert.equal(r.rules.find((x) => x.kind === "D2").verdict, "insufficient");
});
