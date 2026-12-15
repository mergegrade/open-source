import { test } from "node:test";
import assert from "node:assert/strict";
import { bunsSeen, failedTestRuns, listedTests, lowestScored, nameStatusZ, RUN_COLUMNS, runsTests, splitCleanup, testCommands, toolEnv, withYarnRelease } from "./s1-lib.mjs";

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

test("only Archon gets the separate bun (Amendment 2)", () => {
  assert.deepEqual(toolEnv("coleam00/Archon", "/d/bun", "/d/env.sh", "/usr/bin"), { PATH: "/d/bun:/usr/bin", CLAUDE_ENV_FILE: "/d/env.sh" });
  assert.deepEqual(toolEnv("firebase/firebase-tools", "/d/bun", "/d/env.sh", "/usr/bin"), {});
  assert.deepEqual(bunsSeen("x bun test v1.4.5 (a) bun test v1.4.5 (a)"), ["1.4.5"]);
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
