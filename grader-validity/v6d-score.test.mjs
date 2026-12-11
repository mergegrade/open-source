import assert from "node:assert/strict";
import { test } from "node:test";
import { excerpt, hunksOnly, seeded, touchedLines } from "./v6d-score.mjs";

const DIFF = `diff --git a/tmp/x/a.ts b/tmp/y/a.ts
index 1..2 100644
--- a/tmp/x/a.ts
+++ b/tmp/y/a.ts
@@ -2,3 +2,3 @@ ctx
 two
-three
+THREE
 four
@@ -20,2 +20,1 @@
 twenty
-gone
`;

test("hunksOnly drops the headers with local paths", () => {
  const h = hunksOnly(DIFF);
  assert.ok(h.startsWith("@@ -2,3 +2,3 @@"));
  assert.ok(!h.includes("tmp/x"));
  assert.equal(hunksOnly(""), "");
});

test("touchedLines: added lines and the after position of a pure deletion", () => {
  assert.deepEqual(touchedLines(hunksOnly(DIFF)), [3, 21]);
});

test("excerpt keeps touched lines with context and marks gaps", () => {
  const after = Array.from({ length: 30 }, (_, i) => `l${i + 1}`).join("\n");
  assert.equal(excerpt(after, [3], 1), "l2\nl3\nl4");
  assert.equal(excerpt(after, [3, 10], 1), "l2\nl3\nl4\n...\nl9\nl10\nl11");
  assert.equal(excerpt(after, [1], 0), "l1");
});

test("seeded draw is reproducible", () => {
  const items = Array.from({ length: 50 }, (_, i) => i);
  assert.deepEqual(seeded(items, 7), seeded(items, 7));
  assert.notDeepEqual(seeded(items, 7), seeded(items, 8));
});
