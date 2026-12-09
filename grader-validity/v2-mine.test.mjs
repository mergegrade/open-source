import assert from "node:assert/strict";
import { test } from "node:test";
import { groupOf, isScored, parseLog, sizeProblem } from "./v2-mine.mjs";

test("groups by subject, refactors need untouched tests", () => {
  assert.equal(groupOf("refactor(core): split router", ["src/a.ts"]), "refactor");
  assert.equal(groupOf("Clean up the parser", ["src/a.py"]), "refactor");
  assert.equal(groupOf("refactor: fix types", ["src/a.ts"]), null);
  assert.equal(groupOf("refactor: split", ["src/a.ts", "tests/a.test.ts"]), null);
  assert.equal(groupOf("feat: new option", ["src/a.ts"]), "control");
  assert.equal(groupOf("Fix crash on empty input (#12)", ["x.py"]), "control");
  assert.equal(groupOf("chore: bump deps", ["package.json"]), null);
  assert.equal(groupOf("refactoring the prefix handling", ["a.ts"]), "refactor");
});

test("scored paths match MergeGrade's rule", () => {
  assert.ok(isScored("packages/a/src/x.ts"));
  assert.ok(!isScored("packages/a/test/x.ts"));
  assert.ok(!isScored("pkg/test_x.py"));
  assert.ok(!isScored("a/b.d.ts"));
});

test("size rules", () => {
  assert.equal(sizeProblem(100, 110, { added: 10, deleted: 5 }), "");
  assert.equal(sizeProblem(30, 30, { added: 10, deleted: 5 }), "size");
  assert.equal(sizeProblem(100, 130, { added: 30, deleted: 0 }), "size change");
  assert.equal(sizeProblem(100, 101, { added: 3, deleted: 2 }), "churn");
});

test("parses log blocks", () => {
  const c = parseLog("@a1 p1\x1frefactor: x\n\n3\t1\tsrc/a.ts\n-\t-\timg.png\n@b2 p2\x1ffeat: y\n\n1\t0\tb.py");
  assert.equal(c.length, 2);
  assert.equal(c[0].subject, "refactor: x");
  assert.ok(Number.isNaN(c[0].files[1].added));
});

test("pairs match within a repository without replacement", async () => {
  const { pairs } = await import("./v2-sample.mjs");
  const { rng } = await import("./sample.mjs");
  const row = (group, repo, after, added) => ({ group, repo, linesBefore: "100", linesAfter: String(after), added: String(added), deleted: "0", sha: `${group}${after}${added}` });
  const rows = [row("refactor", "a", 100, 20), row("refactor", "a", 110, 10), row("control", "a", 100, 21), row("control", "a", 111, 10), row("refactor", "b", 100, 20)];
  const ps = pairs(rows, rng(1));
  assert.equal(ps.length, 2);
  for (const p of ps) assert.ok(Math.abs(Number(p.refactor.linesAfter) - Number(p.control.linesAfter)) <= 1);
  assert.notEqual(ps[0].control.sha, ps[1].control.sha);
});
