import { test } from "node:test";
import assert from "node:assert/strict";
import { lineDiff, isTest, breakdown, referenceSize } from "./8-edit-breakdown.mjs";

test("lineDiff counts added+removed lines and blocks", () => {
  assert.deepEqual(lineDiff("a\nb\nc", "a\nB\nc"), { changed: 2, hunks: 1 });
  assert.deepEqual(lineDiff("a\nb\nc\nd", "x\nb\nc\ny"), { changed: 4, hunks: 2 });
  assert.deepEqual(lineDiff("", "a\nb"), { changed: 2, hunks: 1 });
});

test("isTest recognises test files", () => {
  assert.ok(isTest("src/a.test.ts") && isTest("test/x.mjs") && isTest("src/osv.test.mjs"));
  assert.ok(!isTest("src/a.ts"));
});

test("breakdown splits pair, test and other files", () => {
  const log = JSON.stringify({ type: "assistant", message: { content: [
    { type: "tool_use", name: "Edit", input: { file_path: "/w/run/src/a.ts", old_string: "x", new_string: "y" } },
    { type: "tool_use", name: "Edit", input: { file_path: "/w/run/src/a.test.ts", old_string: "", new_string: "t" } },
    { type: "tool_use", name: "Write", input: { file_path: "/w/run/src/b.ts", content: "1\n2" } },
  ] } });
  const b = breakdown(log, "src/a.ts");
  assert.equal(b.pairLines, 2); assert.equal(b.testLines, 1); assert.equal(b.otherLines, 2); assert.equal(b.otherFiles, 1); assert.equal(b.writes, 1);
});

test("referenceSize counts pair-file lines", () => {
  const p = "--- a/src/a.ts\n+++ b/src/a.ts\n@@\n-x\n+y\n z\n";
  assert.deepEqual(referenceSize(p, "src/a.ts"), { pair: 2, test: 0 });
});
