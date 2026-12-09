import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { test } from "node:test";
import { JS_TRANSFORMS } from "./transforms-js.mjs";
import { applicable } from "./variants.mjs";
import { rng, stratified } from "./sample.mjs";

const TS = `import b from "b";
import a from "a";
// top comment
const MAX_SIZE = 10;
function helper(value: number): number {
  const result = value * 2;
  return result;
}
function other(input: string) {
  try { return helper(MAX_SIZE) + helper(2); } catch (err) { console.log(err); throw err; }
}
interface Shape { [key: string]: { title: string } }
export function f(count: number) { const label = { count }; return label as Foo; }
`;

test("JS invariants reorder and sort without changing tokens", () => {
  assert.match(JS_TRANSFORMS.I2("a.ts", TS), /function other[\s\S]*function helper/);
  assert.match(JS_TRANSFORMS.I3("a.ts", TS), /^import a from "a";\nimport b from "b";/);
});

test("JS D1 renames by symbol and keeps shorthand keys", () => {
  const out = JS_TRANSFORMS.D1("a.ts", TS);
  assert.match(out, /function helper\(v1: number\)/);
  assert.match(out, /\{ count: v\d+ \}/);
  assert.match(out, /const MAX_SIZE = 10/);
});

test("JS D2–D6 degrade what they name", () => {
  assert.match(JS_TRANSFORMS.D2("a.ts", TS), /helper\(10\)/);
  assert.doesNotMatch(JS_TRANSFORMS.D3("a.ts", TS), /top comment/);
  assert.match(JS_TRANSFORMS.D4("a.ts", TS), /catch \(err\) \{\}/);
  const d6 = JS_TRANSFORMS.D6("a.ts", TS);
  assert.match(d6, /helper\(value: any\): any/);
  assert.match(d6, /\{ \[key: string\]: \{ title: string \} \}/);
  assert.match(d6, /as any/);
  assert.equal(JS_TRANSFORMS.D6("a.js", "function f(x) { return x; }\n"), "function f(x) { return x; }\n");
});

test("applicability needs a change, and ±10% lines for degradations", () => {
  assert.equal(applicable("D3", "a\nb\n", "a\nb\n"), false);
  assert.equal(applicable("I1", "a\n", "a\nb\nc\n"), true);
  assert.equal(applicable("D5", "a\n".repeat(10), "a\n".repeat(12)), false);
  assert.equal(applicable("D5", "a\n".repeat(10), "a\n".repeat(11)), true);
});

const PY = `import sys
import os
MAX_SIZE = 10  # cap

def helper(value: int) -> int:
    result = value * 2
    return result

def other(data: str) -> int:
    try:
        return helper(MAX_SIZE) + helper(value=3)
    except ValueError as err:
        print(err)
        raise
`;

test("Python transforms", () => {
  const dir = mkdtempSync(`${tmpdir()}/gv-`);
  writeFileSync(`${dir}/a.py`, PY);
  const run = (k) => execFileSync("python3", ["-I", new URL("transforms_py.py", import.meta.url).pathname, k, `${dir}/a.py`], { encoding: "utf8" });
  assert.match(run("I3"), /^import os\nimport sys/);
  assert.match(run("D1"), /def helper\(v1: int\)[\s\S]*helper\(value=3\)/);
  assert.match(run("D2"), /helper\(10\)/);
  assert.doesNotMatch(run("D3"), /# cap/);
  assert.match(run("D4"), /except Exception:\n {8}pass\n\n$/);
  assert.match(run("D6"), /def helper\(value\):/);
  assert.equal(run("D4").split("\n").length, PY.split("\n").length);
});

test("sampling is deterministic and caps repositories", () => {
  const rows = Array.from({ length: 40 }, (_, i) => ({ repo: `r${i % 4}`, lines: i }));
  const a = stratified(rows, 12, rng(1), 3);
  assert.deepEqual(a, stratified(rows, 12, rng(1), 3));
  assert.equal(a.length, 12);
  assert.ok(Object.values(Object.groupBy(a, (r) => r.repo)).every((g) => g.length <= 3));
});
