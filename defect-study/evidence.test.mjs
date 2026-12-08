import { test } from "node:test";
import assert from "node:assert/strict";
import { hunksWith, issueRefs, preexisting } from "./evidence.mjs";

const patch = "@@ -1,2 +1,2 @@\n-  const total = sum(a)\n+  const total = sum(a, b)\n@@ -10,1 +10,2 @@\n+  return value ?? fallback\n   end";

test("hunksWith keeps only hunks that add a matched line", () => {
  const out = hunksWith(patch, ["return value ?? fallback"]);
  assert.equal(out.length, 1);
  assert.match(out[0], /fallback/);
});

test("preexisting finds lines the pull request removed and re-added", () => {
  const moved = "@@ -1 +1 @@\n-    if (ready && count > 0) {\n+  if (ready && count > 0) {";
  assert.deepEqual(preexisting(moved, ["if (ready && count > 0) {"]), ["if (ready && count > 0) {"]);
  assert.deepEqual(preexisting(patch, ["return value ?? fallback"]), []);
});

test("issueRefs reads #, GH- and GH# references once each", () => {
  assert.deepEqual(issueRefs("Fix x (GH#64253) (#69445)\n\ncloses #69445, GH-1"), [64253, 69445]);
});

import { closingRefs, isBugLabel } from "./evidence.mjs";

test("closingRefs reads closing keywords only", () => {
  assert.deepEqual(closingRefs("Fixes #12, closes vitejs/vite#34 and see #56. Resolves: #12"), [12, 34]);
});

test("isBugLabel accepts defect labels and rejects not-a-bug", () => {
  assert.equal(isBugLabel("type: bug"), true);
  assert.equal(isBugLabel("regression"), true);
  assert.equal(isBugLabel("🐞 Bug"), true);
  assert.equal(isBugLabel("not a bug"), false);
  assert.equal(isBugLabel("enhancement"), false);
});
