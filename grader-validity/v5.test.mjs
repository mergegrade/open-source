import assert from "node:assert/strict";
import { test } from "node:test";
import { partialSpearman, ranks, residuals, verdict } from "./v5-analyze.mjs";
import { duplicationShares, indentDepth } from "./measures.mjs";

test("ranks average ties", () => assert.deepEqual(ranks([3, 1, 3, 2]), [3.5, 1, 3.5, 2]));

test("residuals remove a linear control", () => {
  const r = residuals([2, 4, 6, 8], [[1, 2, 3, 4]]);
  r.forEach((v) => assert.ok(Math.abs(v) < 1e-9));
});

test("partial Spearman removes a shared size effect", () => {
  const size = Array.from({ length: 200 }, (_, i) => i);
  const noise = size.map((i) => Math.sin(i * 12.9898) * 43758.5453 % 1);
  const x = size.map((s, i) => s + noise[i] * 5);
  const y = size.map((s, i) => s - noise[i] * 5);
  assert.ok(partialSpearman(x, y, [size]) < 0);
});

test("verdict thresholds", () => {
  const r = (v) => ({ verdict: v });
  assert.equal(verdict([r("pass"), r("pass"), r("pass"), r("pass"), r("fail"), r("insufficient")]).label, "valid");
  assert.equal(verdict([r("pass"), r("pass"), r("fail")]).label, "weak");
  assert.equal(verdict([r("pass"), r("fail")]).label, "not shown");
});

test("indent depth and duplication share", () => {
  assert.equal(indentDepth("a\n  b\n    c\n  // x\n", (t) => t.startsWith("//")), 2);
  const share = duplicationShares([{ firstFile: { name: "a.ts", startLoc: { line: 1 }, endLoc: { line: 5 } }, secondFile: { name: "a.ts", startLoc: { line: 11 }, endLoc: { line: 15 } } }], () => 20);
  assert.equal(share("a.ts"), 0.5);
  assert.equal(share("b.ts"), 0);
  assert.equal(share("c.mjs"), "");
});

test("withMeasure drops missing values, including a trailing empty CSV field", async () => {
  const { withMeasure, PAIRS } = await import("./v5-analyze.mjs");
  const types = PAIRS.find((p) => p.measure === "m_types");
  const rows = [
    { language: "python", types: "3", m_tsAny: "", m_pyAnnotated: undefined },
    { language: "python", types: "3", m_tsAny: "", m_pyAnnotated: "0.5" },
    { language: "javascript", types: "3", m_tsAny: "2", m_pyAnnotated: undefined },
  ];
  assert.deepEqual(withMeasure(rows, types).map((r) => r.x), [0.5, -2]);
});
