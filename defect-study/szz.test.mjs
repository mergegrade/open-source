import { test } from "node:test";
import assert from "node:assert/strict";
import { followedFiles, inducedLines, isDefectFix, isTestPath, patchLines, significant } from "./szz.mjs";
import { untestedChange } from "./untested.mjs";

test("a fix subject counts, a typo or docs fix does not, and only the first line decides", () => {
  assert.equal(isDefectFix("fix: null check in parser"), true);
  assert.equal(isDefectFix("Fix typo in error message"), false);
  assert.equal(isDefectFix("docs: fix link"), false);
  assert.equal(isDefectFix("feat: add cache\n\nfixes #12"), false);
});

test("short and generic lines are not used as evidence", () => {
  assert.equal(significant("  }"), "");
  assert.equal(significant("import x from 'y'"), "");
  assert.equal(significant("    if (user.id === owner) {  "), "if (user.id === owner) {");
});

test("patch lines skip the file headers", () => {
  const patch = "--- a/x.ts\n+++ b/x.ts\n@@ -1 +1 @@\n-const total = a + b;\n+const total = a - b;";
  assert.deepEqual(patchLines(patch, "+"), ["const total = a - b;"]);
  assert.deepEqual(patchLines(patch, "-"), ["const total = a + b;"]);
  assert.deepEqual(patchLines(undefined, "+"), []);
});

test("induced lines are the pull request's added lines that the fix removed", () => {
  const pr = "@@\n+const total = a - b;\n+return total * rate;";
  const fix = "@@\n-const total = a - b;\n+const total = a + b;";
  assert.deepEqual(inducedLines(pr, fix), ["const total = a - b;"]);
  assert.deepEqual(inducedLines(pr, "@@\n-unrelated_line = 1"), []);
});

test("test paths in both languages", () => {
  for (const p of ["src/a.test.ts", "tests/test_x.py", "pkg/x_test.py", "a/__tests__/b.js", "conftest.py"]) assert.equal(isTestPath(p), true, p);
  for (const p of ["src/testing_utils.ts", "src/contest.py"]) assert.equal(isTestPath(p), false, p);
});

test("followed files are source files that still exist", () => {
  const files = [
    { filename: "src/a.ts", status: "modified" },
    { filename: "src/a.test.ts", status: "modified" },
    { filename: "src/b.ts", status: "removed" },
    { filename: "README.md", status: "modified" },
  ];
  assert.deepEqual(followedFiles(files).map((f) => f.filename), ["src/a.ts"]);
});

test("a logic change with no test change is flagged", () => {
  const logic = { filename: "src/a.ts", patch: "@@\n+if (count > limit) return null;" };
  const comment = { filename: "src/b.ts", patch: "@@\n+// explains the limit" };
  const spec = { filename: "src/a.test.ts", patch: "@@\n+expect(f(3)).toBe(null);" };
  assert.deepEqual(untestedChange([logic]), { logicFiles: 1, testFiles: 0, untested: 1 });
  assert.deepEqual(untestedChange([logic, spec]), { logicFiles: 1, testFiles: 1, untested: 0 });
  assert.deepEqual(untestedChange([comment]), { logicFiles: 0, testFiles: 0, untested: 0 });
});
