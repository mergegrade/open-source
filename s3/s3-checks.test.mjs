// node --test s3-checks.test.mjs
import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import test from "node:test";
import { jsCompare, replacements, runChecks } from "./s3-checks.mjs";

const isSource = (p) => /\.(tsx?|jsx?|mjs|py)$/.test(p) && !/test/.test(p);
const isTest = (p) => /test/.test(p);

/** `was` and `now`: { path: text } of the whole repository before and after. */
function check(was, now) {
  const dir = mkdtempSync(join(tmpdir(), "s3-"));
  for (const [p, t] of Object.entries(now)) { mkdirSync(dirname(join(dir, p)), { recursive: true }); writeFileSync(join(dir, p), t); }
  const changes = [...new Set([...Object.keys(was), ...Object.keys(now)])].filter((p) => was[p] !== now[p]).map((path) => ({ path, status: was[path] === undefined ? "A" : now[path] === undefined ? "D" : "M" }));
  const before = new Map(Object.entries(was).filter(([p]) => was[p] !== now[p]));
  return runChecks({ dir, tracked: Object.keys(now), changes, before, isSource, isTest });
}
const rules = (found) => found.map((f) => f.rule).join(" ");

const user = (name, n) => `import { ${name} } from "./util";\nexport const v${n} = ${name}(${n});\nconsole.log(v${n});\n`;
const util = "export function oldSum(a: number) {\n  return a + 1;\n}\n";
const utilBoth = `${util}export function newSum(a: number) {\n  return a + 1;\n}\n`;

test("U1 reports the old function when one importer was left behind", () => {
  const was = { "src/util.ts": util, "src/a.ts": user("oldSum", 1), "src/b.ts": user("oldSum", 2), "src/c.ts": user("oldSum", 3) };
  const found = check(was, { ...was, "src/util.ts": utilBoth, "src/a.ts": user("newSum", 1), "src/b.ts": user("newSum", 2) });
  assert.equal(rules(found), "U1");
  assert.deepEqual([found[0].old, found[0].now, found[0].path], ["oldSum", "newSum", "src/c.ts"]);
});

test("U1 says nothing when every importer switched and the old one is gone", () => {
  const was = { "src/util.ts": util, "src/a.ts": user("oldSum", 1), "src/b.ts": user("oldSum", 2) };
  assert.equal(rules(check(was, { "src/util.ts": util.replace("oldSum", "newSum"), "src/a.ts": user("newSum", 1), "src/b.ts": user("newSum", 2) })), "");
});

test("U1 does not count a test that still uses the old one, nor a function of the same name elsewhere", () => {
  const was = { "src/util.ts": util, "src/a.ts": user("oldSum", 1), "src/x.test.ts": user("oldSum", 2), "lib/util.ts": util, "lib/d.ts": user("oldSum", 4) };
  const now = { ...was, "src/util.ts": utilBoth, "src/a.ts": user("newSum", 1) };
  assert.equal(rules(check(was, now)), "");
});

test("U1 works on Python", () => {
  const use = (n) => `from pkg.util import ${n}\n\n\ndef go():\n    return ${n}(1)\n`;
  const was = { "pkg/__init__.py": "", "pkg/util.py": "def old_sum(a):\n    return a\n", "pkg/a.py": use("old_sum"), "pkg/b.py": use("old_sum"), "main.py": "import pkg.a, pkg.b\npkg.a.go()\npkg.b.go()\n" };
  const now = { ...was, "pkg/util.py": `${was["pkg/util.py"]}\n\ndef new_sum(a):\n    return a\n`, "pkg/a.py": use("new_sum") };
  const found = check(was, now);
  assert.equal(rules(found), "U1");
  assert.equal(found[0].path, "pkg/b.py");
});

test("U2 reports an added export nobody names, and not one that is used, documented or public", () => {
  const was = { "src/a.ts": "export const x = 1;\n", "src/b.ts": 'import { x } from "./a";\nconsole.log(x);\n' };
  const add = (extra, more = {}) => check(was, { ...was, "src/a.ts": `export const x = 1;\n${extra}`, ...more });
  const helper = "export function lonely() {\n  return 2;\n}\n";
  assert.equal(rules(add(helper)), "U2");
  assert.equal(rules(add(`${helper}export const y = lonely();\nconsole.log(y);\n`)), "");
  assert.equal(rules(check({ ...was, "README.md": "" }, { ...was, "src/a.ts": `export const x = 1;\n${helper}`, "README.md": "call lonely()" })), "");
  const listed = "function lonely() {\n  return 2;\n}\nexport { lonely };\n";
  assert.equal(rules(add(listed)), "U2");
  const pkg = { "package.json": '{"main":"dist/index.js"}', "src/index.ts": 'export * from "./a";\n' };
  assert.equal(rules(check({ ...was, ...pkg }, { ...was, ...pkg, "src/a.ts": `export const x = 1;\n${helper}` })), "");
});

test("M needs a behaviour change and two files changed in form only", () => {
  const body = (n) => `export function f${n}(a){return a+"${n}"}\nf${n}(1);\n`;
  const tidy = (n) => `// tidy\nexport function f${n}(a) {\n  return a + '${n}';\n}\nf${n}(1)\n`;
  const was = { "a.js": body(1), "b.js": body(2), "c.js": body(3) };
  assert.equal(rules(check(was, { "a.js": body(1).replace("a+", "a*"), "b.js": tidy(2), "c.js": tidy(3) })), "M");
  assert.equal(rules(check(was, { "a.js": body(1).replace("a+", "a*"), "b.js": tidy(2), "c.js": body(3) })), "");
  assert.equal(rules(check(was, { "a.js": tidy(1), "b.js": tidy(2), "c.js": tidy(3) })), "");
});

test("M leaves out lint directives and a rename the main change makes too", () => {
  const use = (n, name) => `export function f${n}(${name}) {\n  return ${name} + ${n};\n}\nf${n}(1);\n`;
  const was = { "a.js": use(1, "alias"), "b.js": use(2, "alias"), "c.js": use(3, "alias") };
  const main = use(1, "title").replace("+ 1", "* 1");
  assert.equal(rules(check(was, { "a.js": main, "b.js": use(2, "title"), "c.js": use(3, "title") })), "");
  assert.equal(rules(check(was, { "a.js": main, "b.js": use(2, "other"), "c.js": use(3, "other") })), "M");
  const lint = "/* eslint-disable no-console */\n";
  assert.equal(rules(check(was, { "a.js": main, "b.js": lint + was["b.js"], "c.js": lint + was["c.js"] })), "");
});

test("M works on Python", () => {
  const body = (n) => `def f${n}(a):\n    return a + ${n}\n\n\nf${n}(1)\n`;
  const was = { "a.py": body(1), "b.py": body(2), "c.py": body(3) };
  assert.equal(rules(check(was, { "a.py": body(1).replace("a +", "a *"), "b.py": `# tidy\n${body(2)}`, "c.py": body(3).replace("a + 3", "(a + 3)") })), "M");
});

test("the token comparison tells a rename from a different call", () => {
  const own = jsCompare("a.ts", "const a = 1;\nuse(a);\n", "const b = 1;\nuse(b);\n");
  assert.deepEqual([own.cosmetic, own.foreign], [true, []]);
  assert.deepEqual(jsCompare("a.ts", "save(1);\n", "drop(1);\n").foreign, [["save", "drop"]]);
  assert.equal(jsCompare("a.ts", 'import { b, a } from "x";\nimport y from "y";\n', "import y from 'y'\nimport { a, b } from 'x'\n").cosmetic, true);
  assert.equal(jsCompare("a.tsx", "const x = <p>hi   there</p>;", "const x = (\n  <p>\n    hi there\n  </p>\n);").cosmetic, true);
});

test("replacements pairs names at the same place only", () => {
  assert.deepEqual(replacements("x = old(1, 2)\n", "x = now(1, 2)\n"), [{ old: "old", now: "now", line: 1 }]);
  assert.deepEqual(replacements("x = old(1)\n", "x = now\n"), []);
});
