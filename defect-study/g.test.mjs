import { test } from "node:test";
import assert from "node:assert/strict";
import { addedLines, isSource, language, replaceAdded, replaceFileLine, sourceChanged, splitSets } from "./gpairs.mjs";
import { capPer, declaredNames, fileSites, lineMutations, maskCode, shuffle } from "./g2.mjs";
import { applyHunks, regionHunks, regionProblem } from "./g3.mjs";
import { seededRandom } from "./e7.mjs";

const ops = (line, lang, names) => lineMutations(line, lang, names).map((m) => `${m.op}:${m.text}`);

test("split.csv with CRLF endings still maps repositories to sets", () => {
  const sets = splitSets([{ repo: "a/b", "set\r": "test\r" }, { repo: "c/d", set: "dev" }]);
  assert.equal(sets.get("a/b"), "test");
  assert.equal(sets.get("c/d"), "dev");
});

test("languages and source paths", () => {
  assert.equal(language("src/a.tsx"), "js");
  assert.equal(language("pkg/b.py"), "py");
  assert.equal(language("README.md"), null);
  assert.ok(isSource("src/a.ts") && !isSource("src/a.test.ts") && !isSource("tests/b.py"));
  assert.equal(sourceChanged([{ filename: "src/a.ts", patch: "@@ -1,1 +1,2 @@\n-x\n+y\n+z" }, { filename: "a.test.ts", patch: "@@ -1 +1 @@\n+q" }]), 3);
});

test("added lines carry their new-file line numbers", () => {
  const patch = "@@ -10,3 +10,4 @@ fn\n a\n-b\n+c\n+d\n e";
  assert.deepEqual(addedLines(patch), [{ line: 11, text: "c" }, { line: 12, text: "d" }]);
});

test("replacing or removing an added line keeps the patch valid", () => {
  const patch = "@@ -1,2 +1,3 @@\n a\n+b\n c\n@@ -10,1 +11,2 @@\n x\n+y";
  assert.equal(replaceAdded(patch, 2, "B"), "@@ -1,2 +1,3 @@\n a\n+B\n c\n@@ -10,1 +11,2 @@\n x\n+y");
  assert.equal(replaceAdded(patch, 2, null), "@@ -1,2 +1,2 @@\n a\n c\n@@ -10,1 +10,2 @@\n x\n+y");
  assert.throws(() => replaceAdded(patch, 3, "z"));
  assert.equal(replaceFileLine("a\nb\nc", 2, null), "a\nc");
});

test("strings and comments are masked", () => {
  assert.equal(maskCode('x = "a < b" // c', "js").replace(/\x01/g, "_"), "x = _______ ____");
  assert.equal(maskCode("y = 'p' # q", "py").replace(/\x01/g, "_"), "y = ___ ___");
});

test("each operator finds its sites in TS/JS", () => {
  assert.ok(ops("  if (a < b) {", "js").includes("boundary:  if (a <= b) {"));
  assert.ok(ops("  if (a < b) {", "js").includes("negate:  if (!(a < b)) {"));
  assert.ok(ops("const ok = a && b;", "js").includes("boolean:const ok = a || b;"));
  assert.ok(ops("const n = user?.name;", "js").includes("guard:const n = user.name;"));
  assert.ok(ops("  if (!user) return null;", "js").includes("guard:null"));
  assert.ok(ops("const p = opts.port ?? 3000;", "js").includes("guard:const p = opts.port;"));
  assert.ok(ops("send(src, dst);", "js").includes("swapArgs:send(dst, src);"));
  assert.ok(ops("const r = await load(x);", "js").includes("await:const r = load(x);"));
  assert.ok(ops("const v = items[i];", "js").includes("offByOne:const v = items[i + 1];"));
  assert.ok(ops("const last = xs.length - 1;", "js").includes("offByOne:const last = xs.length;"));
  assert.ok(ops("let count = 0;", "js").includes("constant:let count = 1;"));
  assert.ok(ops("  throw new Error('bad');", "js").includes("swallow:  return;"));
  assert.ok(ops("total = price + tax;", "js", ["price", "tax"]).includes("wrongVar:total = tax + tax;"));
});

test("each operator finds its sites in Python", () => {
  assert.ok(ops("    if n >= limit:", "py").includes("boundary:    if n > limit:"));
  assert.ok(ops("    if n >= limit:", "py").includes("negate:    if not (n >= limit):"));
  assert.ok(ops("ok = a and b", "py").includes("boolean:ok = a or b"));
  assert.ok(ops("    if user is None: return", "py").includes("guard:null"));
  assert.ok(ops("head = xs[:n]", "py").includes("offByOne:head = xs[:n - 1]"));
  assert.ok(ops("flag = True", "py").includes("constant:flag = False"));
  assert.ok(ops("        raise ValueError(msg)", "py").includes("swallow:        return None"));
});

test("comments, strings, imports and logging are not sites", () => {
  assert.deepEqual(ops("// if (a < b) return 0;", "js"), []);
  assert.deepEqual(ops('const s = "a && b";', "js"), []);
  assert.deepEqual(ops("import { a } from './b';", "js"), []);
  assert.deepEqual(ops("console.log(a < b, 0);", "js"), []);
  assert.deepEqual(ops("logger.info('x %s', 0)", "py"), []);
});

test("declared names feed wrong-variable sites; sites keep their line", () => {
  assert.deepEqual(declaredNames(["const total = 1;", "function f(alpha, beta) {"], "js"), ["total", "alpha", "beta"]);
  const sites = fileSites([{ line: 7, text: "let count = 0;" }], "js");
  assert.ok(sites.some((s) => s.line === 7 && s.op === "constant" && s.original === "let count = 0;"));
});

test("seeded shuffle repeats; caps keep the first items per key", () => {
  assert.deepEqual(shuffle([1, 2, 3, 4, 5], seededRandom(20261207)), shuffle([1, 2, 3, 4, 5], seededRandom(20261207)));
  assert.deepEqual(capPer(["a", "a", "b", "a"], (x) => x, 2), ["a", "a", "b"]);
});

test("G3 takes only fix hunks on lines the pull request wrote, and applies them at its head", () => {
  const pr = "@@ -1,1 +1,3 @@\n start()\n+const limit = items.length;\n+process(items, limit);";
  const fix = "@@ -5,3 +5,3 @@\n start()\n-const limit = items.length;\n+const limit = items.length - 1;\n process(items, limit);";
  const region = regionHunks(pr, fix);
  assert.equal(region.length, 1);
  assert.equal(regionProblem(pr, region), null);
  const head = "a\nstart()\nconst limit = items.length;\nprocess(items, limit);\nz";
  assert.deepEqual(applyHunks(head, region), { text: "a\nstart()\nconst limit = items.length - 1;\nprocess(items, limit);\nz" });
  assert.match(applyHunks("start()\nconst limit = other;\nprocess(items, limit);", region).problem, /exact context/);
});

test("G3 rejects fixes that also change older lines, moved lines or too much", () => {
  const pr = "@@ -1,2 +1,2 @@\n-const old = computeOld(value);\n+const neu = computeNew(value);";
  const both = "@@ -1,2 +1,2 @@\n-const neu = computeNew(value);\n-const other = untouched(value);\n+const neu = fixed(value);";
  assert.match(regionProblem(pr, regionHunks(pr, both)), /did not add/);
  const moved = "@@ -1,1 +1,2 @@\n-const keep = existing(value);\n+const keep = existing(value);\n+const neu = computeNew(value);";
  const fixMoved = "@@ -1,1 +1,1 @@\n-const keep = existing(value);\n+const keep = repaired(value);";
  assert.match(regionProblem(moved, regionHunks(moved, fixMoved)), /only moved/);
  assert.match(regionProblem(pr, []), /no fix hunk/);
});

test("syntax checks: parse errors do not grow, and a change must reach code tokens", async () => {
  const { codeDiffers, stillParses } = await import("./syntax.mjs");
  assert.ok(stillParses("a.ts", "const x = 1;", "const x = 0;"));
  assert.ok(!stillParses("a.ts", "const x = 1;", "const x = (;"));
  assert.ok(!stillParses("a.py", "x = 1\n", "x = (\n"));
  assert.ok(codeDiffers("a.py", "x = a and b\n", "x = a or b\n"));
  assert.ok(!codeDiffers("a.py", 'def f():\n    """a and b"""\n', 'def f():\n    """a or b"""\n'));
  assert.ok(!codeDiffers("a.ts", "// a < b\nconst x = 1;", "// a <= b\nconst x = 1;"));
  assert.ok(codeDiffers("a.ts", "const s = `a ${b}`; const x = 1;", "const s = `a ${b}`; const x = 0;"));
  assert.ok(!codeDiffers("a.ts", "const s = `x < y`;", "const s = `x <= y`;"));
});

test("negation never doubles, signed literals and string keys are left alone, test-like paths are not source", () => {
  assert.ok(ops("if (!positives.length) {", "js").includes("negate:if (positives.length) {"));
  assert.ok(ops("if (a === b) {", "js").includes("negate:if (a !== b) {"));
  assert.ok(!ops("if (!(a && b)) {", "js").some((o) => o.startsWith("negate:")));
  assert.ok(ops("    if not usage:", "py").includes("negate:    if usage:"));
  assert.ok(ops("    if x is not None:", "py").includes("negate:    if x is None:"));
  assert.ok(ops("    if k not in seen:", "py").includes("negate:    if k in seen:"));
  assert.ok(!ops("const last = init.at(-1);", "js").some((o) => o.startsWith("constant:")));
  assert.ok(!ops("value = params[key]", "py").some((o) => o.startsWith("offByOne:")));
  assert.ok(ops("value = items[idx]", "py").includes("offByOne:value = items[idx + 1]"));
  for (const p of ["integration/cli-test.ts", "pkg/a.test-d.tsx", "docs/assets/js/ponyfill@2.js", "e2e/run.ts"]) assert.ok(!isSource(p), p);
});

test("arithmetic operands, version tuples and fixtures files are not mutated", () => {
  assert.ok(!ops("const id = String((seq += 1));", "js").some((o) => o.startsWith("constant:")));
  assert.ok(!ops("const end = find(t, i + 1);", "js").some((o) => o.startsWith("constant:")));
  assert.ok(!ops("    if sys.version_info >= (3, 15):", "py").some((o) => o.startsWith("boundary:")));
  assert.ok(!isSource("code/core/src/shared/open-service/fixtures.ts"));
});

test("amendment 1: the site patterns the first check judged invalid are refused", async () => {
  const { siteProblem, guardOperand, isGeneratedFile } = await import("./g2.mjs");
  const at = (code, line, op, original, text, lang = "py", path = "a.py") => siteProblem({ line, op, original, text }, code.split("\n"), lang, path);
  assert.ok(isGeneratedFile("m.py", "# This file was automatically generated from modular_x.py.\nx = 1"));
  assert.equal(guardOperand("        if name_and_version:", "py"), "name_and_version");
  assert.equal(guardOperand("    if (this.reportFile) {", "js"), "this.reportFile");
  assert.match(at("if nv:\n    name, version = nv", 1, "negate", "if nv:", "if not (nv):"), /guard/);
  assert.equal(at("if count > 3:\n    total += 1", 1, "negate", "if count > 3:", "if not (count > 3):"), null);
  assert.match(at("if bad:\n    raise X(msg)", 2, "swallow", "    raise X(msg)", "    return None"), /outside/);
  assert.equal(at("try:\n    go()\nexcept E as e:\n    raise X(msg) from e", 4, "swallow", "    raise X(msg) from e", "    return None"), null);
  assert.match(at("let m = f(x) || [];", 1, "boolean", "let m = f(x) || [];", "let m = f(x) && [];", "js", "a.ts"), /literal default/);
  assert.match(at("q = select(M.a, M.b)", 1, "swapArgs", "q = select(M.a, M.b)", "q = select(M.b, M.a)"), /same object/);
  assert.match(at("  private queued = false", 1, "constant", "  private queued = false", "  private queued = true", "js", "a.ts"), /class field/);
  assert.match(at("  category,", 1, "wrongVar", "  category,", "  suggestions,", "js", "a.ts"), /shorthand/);
  assert.match(at("for p in pats:\n    out += g(p)", 2, "wrongVar", "    out += g(p)", "    pats += g(p)"), /iterated/);
  assert.match(at("attrs = {}\nrt = getattr(dr, 'x')", 2, "wrongVar", "rt = getattr(dr, 'x')", "rt = getattr(attrs, 'x')"), /container/);
});

test("amendment 2: benchmark and lint-config files are not source; a literal default may end the line", async () => {
  const { siteProblem } = await import("./g2.mjs");
  for (const p of ["asv_bench/benchmarks/groupby.py", "benchmarking/run.js", "eslint.config.js", "pkg/.eslintrc.js", "scripts/perf/x.ts"]) assert.ok(!isSource(p), p);
  assert.ok(isSource("src/benchmark_utils.py"));
  const line = 'source = str(p.source) if p.source else p.name or ""';
  assert.match(siteProblem({ line: 1, op: "boolean", original: line, text: line.replace(" or ", " and ") }, [line], "py", "a.py"), /literal default/);
});
