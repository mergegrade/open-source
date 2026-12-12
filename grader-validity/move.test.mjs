// Tests for M's move detector and move-group file (made-up code only).
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import ts from "typescript";
import { detectMoves, filePair, lineTokens, parseUnifiedDiff, repoDiff } from "./move-detect.mjs";
import { groupFile, jsSpecifierHits, pyModuleHits } from "./move-group.mjs";
import { s1 } from "./e1-transform.mjs";

/** A made-up module with `n` functions of about 15 lines each. */
function module(n, name = "calc") {
  const fns = [];
  for (let i = 0; i < n; i++) {
    fns.push(`export function ${name}Step${i}(items: number[], limit: number): number {
  let total = ${i};
  for (const item of items) {
    if (item > limit) {
      total += item * ${i + 2} - limit;
    } else if (item < -limit) {
      total -= Math.abs(item) % ${i + 3};
    } else {
      total += Math.floor(item / ${i + 1});
    }
  }
  const label = "step-${i}-" + String(total);
  console.debug(label, items.length, limit);
  return total > 1000 ? 1000 : total;
}`);
  }
  return `import { log } from "./log";\n\n${fns.join("\n\n")}\n`;
}

function tmp(files) {
  const dir = mkdtempSync(join(tmpdir(), "mv-"));
  for (const [p, t] of Object.entries(files)) {
    mkdirSync(dirname(join(dir, p)), { recursive: true });
    writeFileSync(join(dir, p), t);
  }
  return dir;
}

test("lineTokens drops layout, comments, imports and export", () => {
  assert.deepEqual(lineTokens("  export function f(a, b) {"), ["function", "f", "(", "a", ",", "b", ")", "{"]);
  assert.deepEqual(lineTokens("// a comment"), []);
  assert.deepEqual(lineTokens('import { a } from "./a";'), []);
  assert.deepEqual(lineTokens("from .calc import step"), []);
  assert.deepEqual(lineTokens("export { a, b };"), []);
  assert.deepEqual(lineTokens('const x = "a b";'), ["const", "x", "=", '"a b"', ";"]);
});

test("the S1 split of a file is a move and a split-out", () => {
  const text = module(6);
  const r = s1("src/calc.ts", text);
  const dir = tmp({ "before/calc.ts": text, "main/calc.ts": r.main, "part/calc_part.ts": r.part });
  const files = [filePair(join(dir, "before/calc.ts"), join(dir, "main/calc.ts"), "src/calc.ts"), filePair(null, join(dir, "part/calc_part.ts"), r.partPath)];
  const out = detectMoves(files);
  assert.equal(out.flagged, true);
  assert.equal(out.splitOut, true);
  assert.equal(out.moves[0].from, "src/calc.ts");
  assert.equal(out.moves[0].to, "src/calc_part.ts");
  assert.ok(out.moves[0].toShare > 0.9);
});

test("a re-wrapped split still matches; a single-file change never does", () => {
  const text = module(6);
  const r = s1("src/calc.ts", text);
  const rewrapped = r.part.replaceAll("total += ", "total +=\n      ").replaceAll("  ", "    ");
  const dir = tmp({ "before/calc.ts": text, "main/calc.ts": r.main, "part/calc_part.ts": rewrapped, "n/calc.ts": text.replace("step-0", "step-zero") });
  const moved = detectMoves([filePair(join(dir, "before/calc.ts"), join(dir, "main/calc.ts"), "src/calc.ts"), filePair(null, join(dir, "part/calc_part.ts"), r.partPath)]);
  assert.equal(moved.splitOut, true);
  const single = detectMoves([filePair(join(dir, "before/calc.ts"), join(dir, "n/calc.ts"), "src/calc.ts")]);
  assert.equal(single.flagged, false);
});

test("copying code without removing it is not a move", () => {
  const text = module(4);
  const dir = tmp({ "a.ts": text, "b.ts": module(4) });
  const out = detectMoves([filePair(join(dir, "a.ts"), join(dir, "a.ts"), "a.ts"), filePair(null, join(dir, "b.ts"), "b.ts")]);
  assert.equal(out.flagged, false);
});

test("a small moved helper stays under the bar", () => {
  const helper = "function tiny(a: number) {\n  return a + 1;\n}\n";
  const out = detectMoves([
    { path: "a.ts", removed: helper.split("\n"), added: [] },
    { path: "b.ts", isNew: true, removed: [], added: helper.split("\n") },
  ]);
  assert.equal(out.flagged, false);
});

test("in a repository: a rename is not a move, a split is, a deleted source is not a split", () => {
  const dir = tmp({});
  const g = (args) => execFileSync("git", args, { cwd: dir, encoding: "utf8" }).trim();
  g(["init", "-q"]);
  writeFileSync(join(dir, "calc.ts"), module(6));
  writeFileSync(join(dir, "other.ts"), module(4, "other"));
  g(["add", "-A"]);
  g(["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "base"]);
  const base = g(["rev-parse", "HEAD"]);
  // Head: calc.ts renamed unchanged; other.ts split.
  g(["mv", "calc.ts", "calculator.ts"]);
  const r = s1("other.ts", module(4, "other"));
  writeFileSync(join(dir, "other.ts"), r.main);
  writeFileSync(join(dir, r.partPath), r.part);
  g(["add", "-A"]);
  g(["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "head"]);
  const head = g(["rev-parse", "HEAD"]);
  const out = detectMoves(repoDiff(dir, base, head));
  assert.equal(out.moves.length, 1);
  assert.equal(out.moves[0].from, "other.ts");
  assert.equal(out.splitOut, true);
  // Whole file deleted and rewritten under a new name with most lines changed: a move, not a split.
  const deleted = detectMoves([
    { path: "old.ts", deleted: true, removed: module(4).split("\n"), added: [] },
    { path: "new.ts", isNew: true, removed: [], added: module(4).split("\n") },
  ]);
  assert.equal(deleted.flagged, true);
  assert.equal(deleted.splitOut, false);
});

test("parseUnifiedDiff reads new files and renames and skips other languages", () => {
  const diff = [
    "diff --git a/x.ts b/y.ts",
    "similarity index 90%",
    "rename from x.ts",
    "rename to y.ts",
    "@@ -1 +1 @@",
    "-a",
    "+b",
    "diff --git a/n.py b/n.py",
    "new file mode 100644",
    "--- /dev/null",
    "+++ b/n.py",
    "@@ -0,0 +1 @@",
    "+x = 1",
    "diff --git a/r.md b/r.md",
    "@@ -1 +1 @@",
    "-a",
    "+b",
  ].join("\n");
  const files = parseUnifiedDiff(diff);
  assert.deepEqual(files.map((f) => [f.path, f.oldPath, f.isNew]), [["y.ts", "x.ts", false], ["n.py", null, true]]);
});

test("specifier and module matching", () => {
  assert.equal(jsSpecifierHits("src/a/calc.ts", "./calc_part", ["src/a/calc_part.ts"]), true);
  assert.equal(jsSpecifierHits("src/a/calc.ts", "./calc_part.js", ["src/a/calc_part.ts"]), true);
  assert.equal(jsSpecifierHits("src/a/calc.ts", "../calc_part", ["src/a/calc_part.ts"]), false);
  assert.equal(jsSpecifierHits("src/a/calc.ts", "calc_part", ["src/a/calc_part.ts"]), false);
  assert.equal(pyModuleHits("pkg/calc.py", ".calc_part", ["pkg/calc_part.py"]), true);
  assert.equal(pyModuleHits("pkg/sub/calc.py", "..calc_part", ["pkg/calc_part.py"]), true);
  assert.equal(pyModuleHits("pkg/calc.py", "pkg.calc_part", ["src/pkg/calc_part.py"]), true);
  assert.equal(pyModuleHits("pkg/calc.py", "os.path", ["pkg/calc_part.py"]), false);
});

test("the group file of an S1 split holds every function once and parses", () => {
  const text = module(6);
  const r = s1("src/calc.ts", text);
  const v = groupFile({ path: "src/calc.ts", text: r.main }, [{ path: r.partPath, text: r.part }]);
  for (let i = 0; i < 6; i++) assert.equal(v.split(`function calcStep${i}(`).length, 2, `calcStep${i}`);
  assert.equal(v.split('from "./log"').length, 2, "the shared import is kept once");
  assert.ok(!v.includes("calc_part"), "the import of the part is gone");
  const sf = ts.createSourceFile("v.ts", v, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);
  assert.equal(sf.parseDiagnostics.length, 0);
});

test("the group file of a Python split", () => {
  const main = "import os\nfrom .calc_part import later, last\n\n\ndef first(x):\n    return os.sep + str(x)\n";
  const part = "import os\nfrom .calc import first\n\n\ndef later(x):\n    return first(x) * 2\n\n\ndef last(x):\n    return (\n        x\n    )\n";
  const v = groupFile({ path: "pkg/calc.py", text: main }, [{ path: "pkg/calc_part.py", text: part }]);
  assert.equal(v.split("import os").length, 2);
  assert.ok(!v.includes("calc_part") && !v.includes("from .calc import"));
  for (const f of ["def first", "def later", "def last"]) assert.ok(v.includes(f), f);
});

test("a member's new import is hoisted after the primary's imports", () => {
  const main = 'import { a } from "./a";\nimport { b } from "./b_part";\n\nexport const x = a + b;\n';
  const part = 'import { c } from "./c";\n\nexport const b = c * 2;\n';
  const v = groupFile({ path: "b.ts", text: main }, [{ path: "b_part.ts", text: part }]);
  assert.equal(v, 'import { a } from "./a";\nimport { c } from "./c";\n\nexport const x = a + b;\n\nexport const b = c * 2;\n');
});

test("amendment 1: two files that each re-indent shared boilerplate are not a move", () => {
  const boiler = module(3, "modal").split("\n");
  const reindent = (lines) => lines.map((l) => (l ? `  ${l}` : l));
  const out = detectMoves([
    { path: "a.ts", removed: boiler, added: reindent(boiler) },
    { path: "b.ts", removed: boiler, added: reindent(boiler) },
  ]);
  assert.equal(out.flagged, false);
});

test("amendment 1: a split whose source file is also re-indented is still a move", () => {
  const text = module(6);
  const r = s1("src/calc.ts", text);
  const main = r.main.split("\n").map((l) => (l ? `  ${l}` : l)).join("\n");
  const dir = tmp({ "before/calc.ts": text, "main/calc.ts": main, "part/calc_part.ts": r.part });
  const out = detectMoves([filePair(join(dir, "before/calc.ts"), join(dir, "main/calc.ts"), "src/calc.ts"), filePair(null, join(dir, "part/calc_part.ts"), r.partPath)]);
  assert.equal(out.splitOut, true);
});

test("amendment 1: generated and bundled files are left out", () => {
  const code = module(4).split("\n");
  const bundle = [code.join(" ")]; // one long line, as a minified bundle
  assert.ok(bundle[0].length >= 1000);
  const long = detectMoves([
    { path: "src/a.js", removed: bundle, added: [] },
    { path: "src/b.js", isNew: true, removed: [], added: bundle },
  ]);
  assert.equal(long.flagged, false);
  assert.equal(long.generated, 2);
  const byPath = detectMoves([
    { path: "dist/a.js", removed: code, added: [] },
    { path: "dist/b.js", isNew: true, removed: [], added: code },
  ]);
  assert.equal(byPath.flagged, false);
});
