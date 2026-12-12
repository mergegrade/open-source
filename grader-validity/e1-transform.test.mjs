import assert from "node:assert/strict";
import { test } from "node:test";
import { exportedNames, n1, n2, p1, permutation, s1, syntaxErrors, topLevelFunctions, transformAll } from "./e1-transform.mjs";

const SRC = `import { readFile } from "node:fs";
import { long_imported_name_one, long_imported_name_two, long_name_three } from "./longer";

const LIMIT = 3;

/** Adds. */
export function add(a: number, b: number): number {
  const total = a + b;
  return total;
}

function twice(x: number) {
  return add(x, x);
}

export function clamp(value: number) {
  const max = LIMIT;
  return value > max ? max : value;
}

export function describe(name: string) {
  const o = { name };
  return o.name + twice(LIMIT);
}

export const arrow = (n: number) => n + 1;
`;

test("permutation is seeded and never the identity", () => {
  assert.deepEqual(permutation(4, 1), permutation(4, 1));
  for (let n = 2; n < 8; n++) assert.notDeepEqual(permutation(n), [...Array(n).keys()]);
});

test("counts top-level functions, including const arrows", () => {
  assert.equal(topLevelFunctions("a.ts", SRC), 5);
});

test("N1 reformats without changing exports", async () => {
  const r = await n1("a.ts", SRC);
  assert.equal(r.width, 80); // the sample is already laid out at 120
  assert.notEqual(r.text, SRC);
  assert.deepEqual(syntaxErrors("a.ts", r.text), []);
  assert.deepEqual(exportedNames("a.ts", r.text), exportedNames("a.ts", SRC));
});

test("N2 moves only function declarations and keeps their text", () => {
  const r = n2("a.ts", SRC);
  assert.notEqual(r.text, SRC);
  assert.deepEqual(syntaxErrors("a.ts", r.text), []);
  for (const fn of ["export function add", "function twice", "export function clamp", "export function describe"]) assert.ok(r.text.includes(fn));
  assert.ok(r.text.includes("/** Adds. */\nexport function add"));
  assert.ok(r.text.trimEnd().endsWith("export const arrow = (n: number) => n + 1;"));
});

test("S1 moves the bottom half, imports it back and keeps the public API", () => {
  const r = s1("src/a.ts", SRC);
  assert.equal(r.partPath, "src/a_part.ts");
  assert.equal(r.moved, 2);
  assert.ok(!r.main.includes("function describe"));
  assert.ok(r.main.includes('import { clamp, describe } from "./a_part";'));
  assert.ok(r.main.includes("export { clamp, describe };"));
  assert.ok(r.part.includes('import { LIMIT, twice } from "./a";'));
  assert.deepEqual(r.addedExports, ["LIMIT", "twice"]);
  assert.deepEqual(syntaxErrors("src/a_part.ts", r.part), []);
  assert.deepEqual(exportedNames("a.ts", r.main), [...exportedNames("a.ts", SRC), "LIMIT", "twice"].sort());
});

test("P1 renames locals and parameters, not exports or properties", () => {
  const r = p1("a.ts", SRC);
  assert.deepEqual(syntaxErrors("a.ts", r.text), []);
  assert.ok(!/\btotal\b/.test(r.text));
  assert.ok(r.text.includes("{ name: v"));
  assert.ok(r.text.includes(".name"));
  assert.deepEqual(exportedNames("a.ts", r.text), exportedNames("a.ts", SRC));
  assert.ok(r.text.includes("export function add(v"));
});

test("transformAll reports every transform", async () => {
  const { report } = await transformAll("a.ts", SRC);
  for (const id of ["N1", "N2", "S1", "P1"]) assert.equal(report[id].status, "ok", JSON.stringify(report[id]));
});
