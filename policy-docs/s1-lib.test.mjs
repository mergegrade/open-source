import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { amend5Due, bunsSeen, failedTestRuns, keepImports, listedTests, lowestScored, nameStatusZ, RUN_COLUMNS, runsTests, splitCleanup, testCommands, testRuns, toolEnv, withYarnRelease, YARN_SCRIPT } from "./s1-lib.mjs";

test("the three lowest scored neighbours, ties by path, unscored passed over", () => {
  const s = (path, score, status = "scored") => ({ path, score, status });
  assert.deepEqual(lowestScored([s("d", 50), s("b", 40), s("a", 40), s("x", undefined, "too_large"), s("c", 90)]), ["a", "b", "d"]);
  assert.deepEqual(lowestScored([s("x", null, "unsupported")]), []);
});

test("listed tests: guards first, each once", () => {
  assert.deepEqual(listedTests(["a.test.ts"], { b: ["b.test.ts", "a.test.ts"], c: [] }), ["a.test.ts", "b.test.ts"]);
});

test("a cleanup's test files are put back, new ones do not count as edited", () => {
  const c = nameStatusZ("M\0src/a.ts\0A\0src/a b.ts\0M\0src/a.test.ts\0A\0src/b.test.ts\0D\0e2e/x.ts\0");
  const out = splitCleanup(c, { "src/a.ts": "source", "src/a b.ts": "source", "src/a.test.ts": "test", "src/b.test.ts": "test", "e2e/x.ts": "heavy" });
  assert.deepEqual(out.kept.map((x) => x.path), ["src/a.ts", "src/a b.ts"]);
  assert.deepEqual(out.tests.map((x) => x.path), ["src/a.test.ts", "src/b.test.ts", "e2e/x.ts"]);
  assert.deepEqual(out.edited.map((x) => x.path), ["src/a.test.ts", "e2e/x.ts"]);
});

test("only code is kept; documents, agent files and settings are put back (Amendment 1)", () => {
  const c = ["CLAUDE.md", "docs/a.md", ".claude/settings.json", ".claude/hooks/x.mjs", ".mcp.json", "package.json", "src/a.ts", "src/b.tsx"].map((path) => ({ status: "M", path }));
  const out = splitCleanup(c, {});
  assert.deepEqual(out.kept.map((x) => x.path), ["src/a.ts", "src/b.tsx"]);
  assert.equal(out.other.length, 6);
  assert.equal(out.tests.length, 0);
});

test("the tree's own yarn release replaces the named one everywhere", () => {
  const spec = { install: [["node", ".yarn/releases/yarn-4.19.0.cjs", "install"]], bash: ["Bash(node .yarn/releases/yarn-4.19.0.cjs:*)"] };
  assert.deepEqual(withYarnRelease(spec, [".yarn/releases/yarn-4.17.1.cjs"]), { install: [["node", ".yarn/releases/yarn-4.17.1.cjs", "install"]], bash: ["Bash(node .yarn/releases/yarn-4.17.1.cjs:*)"] });
  assert.equal(withYarnRelease(spec, []), spec);
});

test("only a repository with a tool folder gets one (Amendments 2 and 4)", () => {
  const tools = { "coleam00/Archon": "/d/bun", "actualbudget/actual": "/d/yarn" };
  assert.deepEqual(toolEnv("coleam00/Archon", tools, "/usr/bin"), { PATH: "/d/bun:/usr/bin", CLAUDE_ENV_FILE: "/d/bun/session-env.sh" });
  assert.equal(toolEnv("actualbudget/actual", tools, "/usr/bin").PATH, "/d/yarn:/usr/bin");
  assert.deepEqual(toolEnv("firebase/firebase-tools", tools, "/usr/bin"), {});
  assert.deepEqual(bunsSeen("x bun test v1.4.5 (a) bun test v1.4.5 (a)"), ["1.4.5"]);
});

test("yarn runs the release of the tree around the working folder (Amendment 4)", () => {
  const root = mkdtempSync(join(tmpdir(), "s1-yarn-"));
  try {
    mkdirSync(join(root, "t", ".yarn", "releases"), { recursive: true });
    mkdirSync(join(root, "t", "packages", "a b"), { recursive: true });
    writeFileSync(join(root, "t", ".yarn", "releases", "yarn-4.0.0.cjs"), "console.log(JSON.stringify(process.argv.slice(2)))");
    writeFileSync(join(root, "yarn"), YARN_SCRIPT, { mode: 0o755 });
    const run = (cwd) => execFileSync(join(root, "yarn"), ["workspace", "x y", "--z"], { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
    assert.deepEqual(JSON.parse(run(join(root, "t", "packages", "a b"))), ["workspace", "x y", "--z"]);
    assert.throws(() => run(root));
  } finally { rmSync(root, { recursive: true, force: true }); }
});

test("of a package.json only the change to `imports` is kept (Amendment 4)", () => {
  const base = '{\n  "name": "a",\n  "imports": {\n    "#x": "./x.ts"\n  },\n  "files": ["a", "b"],\n  "nested": { "imports": 1 }\n}\n';
  const edited = base.replace('"./x.ts"', '"./x.ts",\n    "#y{": "./y.ts"').replace('"name": "a"', '"name": "b"').replace('["a", "b"]', '[]');
  assert.equal(keepImports(base, edited), base.replace('"./x.ts"', '"./x.ts",\n    "#y{": "./y.ts"'));
  assert.equal(keepImports(base, base.replace('"name": "a"', '"name": "b"')), null);
  assert.equal(keepImports(base, "{ broken"), null);
  const none = '{\n  "name": "a"\n}\n';
  assert.equal(keepImports(none, '{\n  "imports": { "#x": "./x.ts" },\n  "name": "c"\n}\n'), '{\n  "name": "a",\n  "imports": { "#x": "./x.ts" }\n}\n');
  assert.deepEqual(JSON.parse(keepImports(base, none)), { name: "a", files: ["a", "b"], nested: { imports: 1 } });
});

test("desktop-client's tests run from their own package (Amendment 3)", () => {
  const t = ["npx", "vitest", "run"];
  const repo = "actualbudget/actual";
  assert.deepEqual(testCommands(repo, t, ["packages/desktop-client/src/a.test.ts"]), [{ cmd: [...t, "src/a.test.ts"], dir: "packages/desktop-client" }]);
  assert.deepEqual(testCommands(repo, t, ["packages/desktop-client/src/a.test.ts", "packages/api/b.test.ts"]),
    [{ cmd: [...t, "packages/api/b.test.ts"], dir: "" }, { cmd: [...t, "src/a.test.ts"], dir: "packages/desktop-client" }]);
  assert.deepEqual(testCommands(repo, t, ["packages/desktop-client-x/a.test.ts"]), [{ cmd: [...t, "packages/desktop-client-x/a.test.ts"], dir: "" }]);
  assert.deepEqual(testCommands("o/r", t, ["packages/desktop-client/a.test.ts"]), [{ cmd: [...t, "packages/desktop-client/a.test.ts"], dir: "" }]);
});

test("tests that failed together before the cleanup are run one file at a time (Amendment 5)", () => {
  const t = ["npx", "vitest", "run"];
  const own = "packages/desktop-client/src/a.test.ts";
  assert.deepEqual(testRuns("o/r", t, ["a.test.ts", "b.test.ts"]), [{ cmd: [...t, "a.test.ts", "b.test.ts"], dir: "" }]);
  assert.deepEqual(testRuns("o/r", t, ["a.test.ts", "b.test.ts"], true), [{ cmd: [...t, "a.test.ts"], dir: "" }, { cmd: [...t, "b.test.ts"], dir: "" }]);
  assert.deepEqual(testRuns("actualbudget/actual", t, [own, "b.test.ts"], true), [{ cmd: [...t, "src/a.test.ts"], dir: "packages/desktop-client" }, { cmd: [...t, "b.test.ts"], dir: "" }]);
});

test("only rows failed by the old check are due again (Amendment 5)", () => {
  const row = { status: "cleanup_invalid" };
  assert.ok(amend5Due(row, { listed_tests_ok_before: 0 }));
  assert.ok(!amend5Due(row, { listed_tests_ok_before: 1 }));
  assert.ok(!amend5Due(row, { listed_tests_ok_before: 0, cleanup_checked_apart: 1 }));
  assert.ok(!amend5Due({ status: "cleanup_error" }, { listed_tests_ok_before: 0 }));
  assert.ok(!amend5Due({ status: "ok" }, { listed_tests_ok_before: 0 }));
});

test("which commands run tests", () => {
  const cmd = ["npx", "vitest", "run"];
  assert.ok(runsTests("cd x && npx vitest run", [], cmd));
  assert.ok(runsTests("npx  vitest run src/a", [], cmd));
  assert.ok(!runsTests("echo npx vitest run", [], cmd));
  assert.ok(!runsTests("bun run test:all", [], ["bun", "run", "test"]));
  assert.ok(runsTests("bun test src/a.test.ts", ["src/a.test.ts"], ["bun", "run", "test"]));
});

test("failed test runs stop at the first success", () => {
  const use = (id, command) => JSON.stringify({ type: "assistant", message: { content: [{ type: "tool_use", id, name: "Bash", input: { command } }] } });
  const res = (id, is_error) => JSON.stringify({ type: "user", message: { content: [{ type: "tool_result", tool_use_id: id, is_error }] } });
  const s = [use("1", "npx vitest run"), res("1", true), use("2", "ls"), res("2", false), use("3", "npx vitest run"), res("3", true), use("4", "npx vitest run"), res("4", false), use("5", "npx vitest run"), res("5", true)].join("\n");
  assert.equal(failedTestRuns(s, [], ["npx", "vitest", "run"]), 2);
  assert.equal(failedTestRuns("", [], ["npx"]), 0);
});

test("columns as preregistered", () => {
  assert.equal(RUN_COLUMNS.length, 4 + 13 + 18);
  assert.equal(new Set(RUN_COLUMNS).size, RUN_COLUMNS.length);
});
