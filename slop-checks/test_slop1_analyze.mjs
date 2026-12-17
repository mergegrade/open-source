import { test } from "node:test";
import assert from "node:assert/strict";
import { wilson, quantile, finalLabels, precision, decide, agreement, computeResults } from "./slop1-analyze.mjs";

test("wilson matches known values", () => {
  const [lo, hi] = wilson(9, 10);
  assert.ok(Math.abs(lo - 0.5958) < 1e-3 && Math.abs(hi - 0.9821) < 1e-3);
  assert.deepEqual(wilson(0, 0), [null, null]);
});

test("quantile interpolates", () => {
  assert.equal(quantile([1, 2, 3, 4, 5], 0.5), 3);
  assert.equal(quantile([0, 10], 0.95), 9.5);
});

test("final label: user first, then agreement, else pending", () => {
  const review = [{ n: "1", sets: "t100" }, { n: "2", sets: "t50" }, { n: "3", sets: "t100+t50" }];
  const items = finalLabels(review, [{ n: "1", label: "call" }, { n: "2", label: "no" }, { n: "3", label: "no" }], [{ n: "1", label: "call" }, { n: "2", label: "extract" }, { n: "3", label: "extract" }], [{ n: "3", label: "extract" }]);
  assert.deepEqual(items.map((i) => [i.label, i.source]), [["call", "agreed"], [null, "pending"], ["extract", "user"]]);
  const p = precision(items, "t100");
  assert.equal(p.correct, 2); assert.equal(p.labelled, 2); assert.equal(p.pending, 0);
  assert.equal(precision(items, "t50").pending, 1);
});

test("decide picks the passing set with more correct items", () => {
  assert.equal(decide({ t100: { passes: true, precision: { correct: 5 } }, t50: { passes: true, precision: { correct: 9 } } }).chosen, "t50");
  assert.equal(decide({ t100: { passes: false }, t50: { passes: false } }).verdict, "not shown");
});

test("agreement kappa is 1 for identical binary labels", () => {
  const a = agreement([{ claude: "call", openai: "extract" }, { claude: "no", openai: "no" }]);
  assert.equal(a.agree3, 0.5); assert.equal(a.agree2, 1); assert.equal(a.kappa2, 1);
});

test("a set with pending items does not pass", () => {
  const r = computeResults({
    prs: [{ repo: "a", pr: "1", kind: "human", status: "ok", ms: "1000", truncated: "0", added_lines: "10", t100: "1", t50: "1" }],
    clones: [], seeded: [{ status: "ok", variant: "exact", found_t100: "1", found_t50: "1" }],
    review: [{ n: "1", sets: "t100+t50" }], claude: [{ n: "1", label: "call" }], openai: [], user: [],
  });
  assert.equal(r.sets.t100.passes, false);
  assert.equal(r.decision.verdict, "not shown");
});

test("with split timings, a set whose fetch + run p95 is over 25 s does not pass", () => {
  const prs = Array.from({ length: 20 }, (_, i) => ({ repo: "a", pr: String(i), kind: "human", status: "ok", ms: "1", ms_fetch: "2000", ms_t100: i >= 18 ? "90000" : "1000", ms_t50: "1000", truncated: "0", added_lines: "10", t100: "1", t50: "1" }));
  const r = computeResults({ prs, clones: [], seeded: [{ status: "ok", variant: "exact", found_t100: "1", found_t50: "1" }], review: [{ n: "1", sets: "t100+t50" }], claude: [{ n: "1", label: "call" }], openai: [{ n: "1", label: "call" }], user: [] });
  assert.equal(r.sets.t50.passes, true);
  assert.equal(r.sets.t100.time.passes, false);
  assert.equal(r.decision.chosen, "t50");
});
