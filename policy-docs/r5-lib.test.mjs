import { test } from "node:test";
import assert from "node:assert/strict";
import { codeChanges, installKey, nameTasks, numstat, parseCsv, scoredPaths, taskFiles, taskPrompt, toCsv } from "./r5-lib.mjs";

test("prompt as preregistered", () => {
  assert.equal(taskPrompt("Fix x\n\nBody", ["a.test.ts", "b.test.ts"]),
    "Implement the following change in this repository.\n\nFix x\n\nBody\n\nThe tests for this change are already in the working tree:\na.test.ts\nb.test.ts\nMake them pass without editing those files. Do not commit. Stop when the change is complete.");
});

test("task files: tests are added or modified test files; laid-over are test and support", () => {
  const files = [{ path: "src/a.ts", status: "M", side: "source" }, { path: "t/b.test.ts", status: "A", side: "test" }, { path: "t/old.test.ts", status: "D", side: "test" }, { path: "__snapshots__/b.snap", status: "M", side: "support" }];
  const { tests, laid } = taskFiles(files);
  assert.deepEqual(tests, ["t/b.test.ts"]);
  assert.deepEqual(laid.map((f) => f.path), ["t/b.test.ts", "t/old.test.ts", "__snapshots__/b.snap"]);
});

test("install key: manifests and lockfiles only, outside node_modules", () => {
  const a = "100644 blob aa\tpackage.json\n100644 blob bb\tsrc/a.ts\n100644 blob cc\tpackage-lock.json\n";
  assert.equal(installKey(a), installKey(a.replace("bb", "zz")));
  assert.notEqual(installKey(a), installKey(a.replace("cc", "zz")));
  assert.equal(installKey(a), installKey(a + "100644 blob dd\tnode_modules/x/package.json\n"));
});

test("code changes leave out laid-over files and non-code files", () => {
  const ns = "M\tsrc/a.ts\nA\tsrc/new.py\nM\tt/b.test.ts\nM\tREADME.md\nM\tCLAUDE.md";
  assert.deepEqual(codeChanges(ns, ["t/b.test.ts"]).map((c) => c.path), ["src/a.ts", "src/new.py"]);
});

test("scored paths: source side, most added lines, at most 3", () => {
  const changes = ["a.ts", "b.ts", "c.ts", "d.ts", "e.test.ts", "gone.ts"].map((p) => ({ path: p, status: p === "gone.ts" ? "D" : "M" }));
  const counts = numstat("5\t0\ta.ts\n9\t1\tb.ts\n1\t0\tc.ts\n7\t0\td.ts\n50\t0\te.test.ts\n0\t9\tgone.ts\n");
  const sides = { "a.ts": "source", "b.ts": "source", "c.ts": "source", "d.ts": "source", "e.test.ts": "test", "gone.ts": "source" };
  assert.deepEqual(scoredPaths(changes, counts, sides), ["b.ts", "d.ts", "a.ts"]);
});

test("task names and csv round trip", () => {
  assert.deepEqual(nameTasks([{ candidate: "03-01" }, { candidate: "03-04" }]).map((t) => t.task), ["T01", "T02"]);
  const rows = [{ a: 'x,"y"\nz', b: "" }];
  assert.deepEqual(parseCsv(toCsv(rows, ["a", "b"])), rows);
});
