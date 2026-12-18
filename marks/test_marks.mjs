// Tests of the script-file extractor. Run: node --test marks/test_marks.mjs (needs ANALYZER_DIR).
import assert from "node:assert/strict";
import { test } from "node:test";
import { FILE_SCOPE, TOP_SCOPE, marksOf, supports } from "./marks.mjs";

const ANY = "explicitAny";
const UNUSED = "unusedVars";
const LONG = "longFunctions";
const COGNITIVE = "cognitiveViolations";
const DEPTH = "deepNesting";

const body = (lines) => Array.from({ length: lines }, (_, i) => `  total += ${i};`).join("\n");
const longFunction = (name, lines = 70) => `export function ${name}(total: number) {\n${body(lines)}\n  return total;\n}\n`;
const rules = (file) => file.marks.map((m) => `${m.rule}@${m.fn}`).sort();

test("names functions by what the code calls them", async () => {
  const text = [
    "export function plain() { return 1; }",
    "const arrow = () => 2;",
    "class Box {",
    "  size() { return 3; }",
    "  get width() { return 4; }",
    "  #hidden = () => 5;",
    "}",
    "const api = { load() { return [1].map((x) => x); } };",
    "exports.handler = function () { return 6; };",
    "[1].forEach(() => {});",
    "test('retries once', async () => { await run(() => 1); });",
    "(() => 7)();",
  ].join("\n");
  const names = (await marksOf(text, "a.ts")).functions.map((f) => f.name);
  assert.deepEqual(names, ["plain", "arrow", "Box.size", "Box.get width", "Box.#hidden", "api.load", "api.load.[1].map()#1", "exports.handler", "[1].forEach()#1", 'test("retries once")', 'test("retries once").run()#1', "<fn>#1"]);
});

test("ties each rule to its function", async () => {
  const text = [
    longFunction("big"),
    "export function loose(value: any) {",
    "  const unused = 1;",
    "  return value;",
    "}",
    "const top: any = 1;",
    "export default top;",
  ].join("\n");
  const file = await marksOf(text, "a.ts");
  assert.deepEqual(rules(file), [`${ANY}@${TOP_SCOPE}`, `${ANY}@loose`, `${UNUSED}@loose`, `${LONG}@big`].sort());
  assert.equal(file.marks.find((m) => m.rule === UNUSED).detail, "unused");
});

test("reports deep nesting and cognitive complexity inside the method that has them", async () => {
  const nest = "if (a) { if (a) { if (a) { if (a) { if (a) { a += 1; } } } } }";
  const text = `class Runner {\n  go(a: number) {\n    for (;;) { ${nest} ${nest} ${nest} }\n  }\n}\nexport default Runner;\n`;
  const found = rules(await marksOf(text, "a.ts"));
  assert.ok(found.includes(`${DEPTH}@Runner.go`));
  assert.ok(found.includes(`${COGNITIVE}@Runner.go`));
});

test("a file over 400 lines is one file-level mark", async () => {
  const text = Array.from({ length: 410 }, (_, i) => `export const v${i} = ${i};`).join("\n");
  assert.deepEqual(rules(await marksOf(text, "a.js")), [`longFiles@${FILE_SCOPE}`]);
});

test("a file that does not parse has no marks and says so", async () => {
  assert.deepEqual(await marksOf("function (", "a.js"), { parseError: true, functions: [], marks: [] });
});

test("reads JSX by extension and ignores inline disable comments", async () => {
  const jsx = await marksOf("export const View = () => <div />;", "a.tsx");
  assert.equal(jsx.parseError, false);
  const disabled = await marksOf("/* eslint-disable */\nexport const v: any = 1;", "a.ts");
  assert.equal(disabled.marks.length, 1);
});

test("supports only script files", () => {
  assert.equal(supports("src/a.tsx"), true);
  assert.equal(supports("src/a.py"), false);
});

test("the same body under another name has the same hash", async () => {
  const a = (await marksOf(longFunction("big"), "a.ts")).functions[0];
  const b = (await marksOf(`\n\n${longFunction("renamed")}`, "b.ts")).functions[0];
  const c = (await marksOf(longFunction("big", 71), "a.ts")).functions[0];
  assert.equal(a.hash, b.hash);
  assert.notEqual(a.hash, c.hash);
});
