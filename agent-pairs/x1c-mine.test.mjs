import { test } from "node:test";
import assert from "node:assert/strict";
import { candidateProblems, isSource, isTest, parseLog, singleSource } from "./x1c-mine.mjs";

test("isSource keeps library code and drops tests, stories, declarations and fixtures", () => {
  assert.ok(isSource("packages/core/src/router.ts"));
  assert.ok(!isSource("src/router.test.ts"));
  assert.ok(!isSource("src/__tests__/router.ts"));
  assert.ok(!isSource("src/Button.stories.tsx"));
  assert.ok(!isSource("types/index.d.ts"));
  assert.ok(!isSource("test/fixtures/a.js"));
  assert.ok(!isSource("README.md"));
  assert.ok(isTest("src/a.spec.ts") && !isTest("src/a.ts"));
});

test("parseLog reads commits with their parent and numstat", () => {
  const log = "@aaa ppp\n\n3\t1\tsrc/a.ts\n-\t-\tlogo.png\n@bbb aaa\n\n10\t2\tsrc/b.ts\n4\t0\tsrc/b.test.ts\n";
  const c = parseLog(log);
  assert.equal(c.length, 2);
  assert.deepEqual(c[1], { sha: "bbb", parent: "aaa", files: [{ path: "src/b.ts", added: 10, deleted: 2 }, { path: "src/b.test.ts", added: 4, deleted: 0 }] });
  assert.ok(Number.isNaN(c[0].files[1].added));
});

test("singleSource needs exactly one changed source file and a parent", () => {
  assert.equal(singleSource({ sha: "b", parent: "a", files: [{ path: "src/b.ts", added: 9, deleted: 1 }, { path: "src/b.test.ts", added: 2, deleted: 0 }] }).path, "src/b.ts");
  assert.equal(singleSource({ sha: "b", parent: "a", files: [{ path: "src/b.ts", added: 1, deleted: 1 }, { path: "src/c.ts", added: 1, deleted: 1 }] }), null);
  assert.equal(singleSource({ sha: "b", parent: undefined, files: [{ path: "src/b.ts", added: 1, deleted: 1 }] }), null);
});

const file = (lines, exports = ["a", "b"]) => [...exports.map((n) => `export function ${n}() {}`), ...Array.from({ length: lines - exports.length }, (_, i) => `const x${i} = ${i};`)].join("\n");

test("candidateProblems applies the size, churn and export rules", () => {
  assert.deepEqual(candidateProblems(file(200), file(210), { added: 60, deleted: 50 }), []);
  assert.ok(candidateProblems(file(100), file(100), { added: 60, deleted: 50 }).includes("size"));
  assert.ok(candidateProblems(file(200), file(240), { added: 60, deleted: 50 }).includes("size change"));
  assert.ok(candidateProblems(file(200), file(200), { added: 20, deleted: 20 }).includes("churn"));
  assert.ok(candidateProblems(file(200), file(200, ["a", "c"]), { added: 60, deleted: 50 }).includes("exports"));
});
