import { test } from "node:test";
import assert from "node:assert/strict";
import { D1, addedWindows, claudeUserMessage, clefFindings, clefRequest, costOf, nearSite, numberedPatch, siteLines } from "./e1.mjs";

const patch = "@@ -1,2 +1,4 @@ fn\n keep\n+const a = 1;\n+const b = a < 2;\n-old\n tail";

test("a patch is numbered by new-file line, removed lines marked", () => {
  assert.equal(numberedPatch(patch), "@@ -1,2 +1,4 @@ fn\nL1   keep\nL2 + const a = 1;\nL3 + const b = a < 2;\n      - old\nL4   tail");
});

test("windows cover added lines, at most 11 lines each", () => {
  assert.deepEqual(addedWindows(patch), [{ from: 2, to: 3 }]);
  const long = "@@ -1,0 +1,30 @@\n" + Array.from({ length: 30 }, (_, i) => `+x${i}`).join("\n");
  assert.deepEqual(addedWindows(long), [{ from: 1, to: 11 }, { from: 12, to: 22 }, { from: 23, to: 30 }]);
});

test("a Clef request asks the five D1 questions about one window", () => {
  const req = clefRequest("a.ts", patch, { from: 2, to: 3 });
  assert.deepEqual(Object.keys(req.questions), Object.keys(D1));
  assert.ok(Object.values(req.questions).every((q) => q.type === "noul" && q.instructions.includes("lines 2-3")));
  assert.match(req.state.source, /L3 \+ const b/);
});

test("Clef yes answers at or above the threshold become findings at the window's middle", () => {
  const raw = { answers: { boundary: { type: "noul", noul: 0.9 }, contract: { type: "noul", noul: 0.2 } } };
  assert.deepEqual(clefFindings(raw, "a.ts", { from: 2, to: 6 }), [{ file: "a.ts", line: 4, category: "boundary", cause: D1.boundary, confidence: 0.9 }]);
  assert.deepEqual(clefFindings({}, "a.ts", { from: 2, to: 6 }), []);
});

test("cost follows the price table", () => {
  assert.equal(costOf("clef", { input_tokens: 1_000_000 }), 0.24);
  assert.equal(costOf("claude-opus-5-5", { input_tokens: 1000, output_tokens: 1000 }), 0.024);
});

test("the Claude message holds the title and numbered source diffs only", () => {
  const msg = claudeUserMessage("Fix x", "body", [{ filename: "src/a.ts", patch }, { filename: "src/a.test.ts", patch }]);
  assert.match(msg, /### src\/a\.ts\n@@/);
  assert.doesNotMatch(msg, /a\.test\.ts/);
});

test("G3 site lines: what only the defective version adds, else what only the clean one adds", () => {
  const defective = "@@ -1,1 +1,2 @@\n keep\n+if (a) go()";
  const clean = "@@ -1,1 +1,2 @@\n keep\n+if (a && b) go()";
  assert.deepEqual(siteLines(defective, clean), [2]);
  assert.deepEqual(siteLines("@@ -1,1 +1,1 @@\n keep", "@@ -1,1 +1,2 @@\n keep\n+guard()"), [2]);
});

test("findings near a site: same file, within ±5 lines", () => {
  const f = [{ file: "a.ts", line: 10 }, { file: "a.ts", line: 20 }, { file: "b.ts", line: 10 }];
  assert.deepEqual(nearSite(f, "a.ts", [14]), [{ file: "a.ts", line: 10 }]);
});
