import { test } from "node:test";
import assert from "node:assert/strict";
import {
  addedPaths, assignBands, band, candidateBySize, diffCounts, exportedNames, footer, harnessError, importedCreated, importSpecifiers,
  namedCriteria, nonBlankLines, pointsReached, promptG, promptP, resolveCandidates, sampleCandidates, schedule, selectFiles, structural, tercileCuts, toCsv,
} from "./h15-lib.mjs";

const lines = (n) => Array.from({ length: n }, (_, i) => `const a${i} = ${i};`).join("\n\n");
const scored = (p) => !/\.test\./.test(p);

test("candidates: extension, product path rule, 80 to 600 non-blank lines", () => {
  assert.equal(nonBlankLines("a\n\n  \nb\n"), 2);
  assert.ok(candidateBySize("src/a.ts", lines(80), scored));
  assert.ok(candidateBySize("src/a.mjs", lines(600), scored));
  assert.ok(!candidateBySize("src/a.ts", lines(79), scored));
  assert.ok(!candidateBySize("src/a.ts", lines(601), scored));
  assert.ok(!candidateBySize("src/a.cjs", lines(100), scored));
  assert.ok(!candidateBySize("src/a.py", lines(100), scored));
  assert.ok(!candidateBySize("src/a.test.ts", lines(100), scored));
});

test("sample: at most 90 per repository, seeded and independent of listing order", () => {
  const many = Array.from({ length: 200 }, (_, i) => `f${i}.ts`);
  const a = sampleCandidates({ app: many, hono: ["x.ts", "y.ts"] });
  const b = sampleCandidates({ app: [...many].reverse(), hono: ["y.ts", "x.ts"] });
  assert.equal(a.app.length, 90);
  assert.equal(a.hono.length, 2);
  assert.deepEqual(a, b);
  assert.notDeepEqual(a.app, many.slice(0, 90));
});

test("bands: low < 50, middle 50 to < 70, high 70 to < 85, none at 85", () => {
  assert.equal(band(49.9), "low");
  assert.equal(band(50), "middle");
  assert.equal(band(69.9), "middle");
  assert.equal(band(70), "high");
  assert.equal(band(84.9), "high");
  assert.equal(band(85), null);
});

const rows = (scores, repo = "app") => scores.map((score, i) => ({ repo, path: `${repo}/${i}.ts`, score, order: i + 1 }));

test("bands stay fixed with 15 or more in each, terciles otherwise", () => {
  const ok = assignBands(rows([...Array(15).fill(40), ...Array(15).fill(60), ...Array(15).fill(75), 90]));
  assert.equal(ok.rule, "fixed");
  assert.equal(ok.rows.filter((r) => r.band === null).length, 1);
  const few = assignBands(rows([...Array(14).fill(40), ...Array(20).fill(60), ...Array(20).fill(75)]));
  assert.equal(few.rule, "terciles");
  assert.deepEqual(tercileCuts([10, 20, 30, 40, 50, 60, 95]), [20, 40]);
});

test("selection: 20 per band, round robin over repositories in seeded order", () => {
  const all = [...rows(Array(30).fill(40), "app"), ...rows(Array(3).fill(45), "hono"), ...rows(Array(30).fill(60), "app"), ...rows(Array(30).fill(75), "hono")]
    .map((r) => ({ ...r, band: band(r.score) }));
  const picked = selectFiles(all, ["app", "analyzer", "hono"]);
  const low = picked.filter((r) => r.band === "low");
  assert.equal(low.length, 20);
  assert.deepEqual(low.slice(0, 6).map((r) => r.repo), ["app", "hono", "app", "hono", "app", "hono"]);
  assert.equal(low.filter((r) => r.repo === "hono").length, 3);
  assert.deepEqual(low.filter((r) => r.repo === "app").map((r) => r.order), Array.from({ length: 17 }, (_, i) => i + 1));
  assert.equal(picked[0].file_id, "h15-01");
  assert.equal(picked.length, 60);
});

test("schedule: every file under G and P once, seeded", () => {
  const files = Array.from({ length: 60 }, (_, i) => ({ file_id: `h15-${i}` }));
  const s = schedule(files);
  assert.equal(s.length, 120);
  assert.equal(new Set(s.map((r) => `${r.file_id}:${r.prompt}`)).size, 120);
  assert.deepEqual(s, schedule(files));
  assert.deepEqual(s.map((r) => r.order), Array.from({ length: 120 }, (_, i) => i + 1));
});

test("prompts: G and P share the footer and differ only in the product's part", () => {
  const finish = "`npm test` and `npm run typecheck` must pass.";
  const g = promptG("src/a.ts", finish);
  assert.ok(g.startsWith("Improve the code quality of the file below without changing its behaviour.\n\nsrc/a.ts\n\n"));
  assert.ok(g.endsWith(footer(finish)));
  assert.ok(footer(finish).startsWith("Keep every exported name and signature of this file. Change other files only as far as this file's change needs it.\n"));
  assert.equal(promptP("FIX", finish), `FIX\n\n${footer(finish)}`);
});

test("named criteria come from the point lines; reached at 3.5", () => {
  const names = { cohesion: "Cohesion", analysability: "Readability", error_handling: "Error handling", file_length: "File length" };
  const text = "intro\n\nsrc/a.ts (D 58.2)\n- Cohesion (2.4/5). Now: x Aim for: y\n- Error handling (3.0/5). Now: x\n- File length: 410 non-blank lines (the bar is 400).";
  const named = namedCriteria(text, names);
  assert.deepEqual(named, ["cohesion", "error_handling"]);
  assert.equal(pointsReached(named, { cohesion: 3.5, error_handling: 3.4 }), 1);
  assert.equal(pointsReached(named, null), null);
});

test("exported names: declarations, lists, default, star exports", () => {
  const src = `export const a = 1, { b, c: [d] } = x;
export function f() {}
export default class {}
export type T = number;
export interface I {}
export { g as h, k };
export * from "./m";
export * as ns from "./n";
const notMe = 2;`;
  assert.deepEqual(exportedNames("a.ts", src), ["* from ./m", "I", "T", "a", "b", "d", "default", "f", "h", "k", "ns"].sort());
  assert.deepEqual(exportedNames("a.ts", "export async function f() {}"), exportedNames("a.ts", "async function f() {}\nexport { f };"));
  assert.notDeepEqual(exportedNames("a.ts", "export function f() {}"), exportedNames("a.ts", "export function g() {}"));
  assert.deepEqual(exportedNames("a.tsx", "export const C = () => <div/>;"), ["C"]);
});

test("imports: static, export-from, dynamic and require", () => {
  const src = `import a from "./a"; import "./side.js"; export { b } from "../b"; const c = await import("./c"); const d = require("pkg");`;
  assert.deepEqual(importSpecifiers("src/x.ts", src).sort(), ["../b", "./a", "./c", "./side.js", "pkg"]);
});

test("extract module: a created source file the target imports, by relative path", () => {
  assert.ok(resolveCandidates("src/x/a.ts", "./util.js").includes("src/x/util.ts"));
  assert.ok(resolveCandidates("src/x/a.ts", "../lib").includes("src/lib/index.ts"));
  assert.deepEqual(resolveCandidates("src/x/a.ts", "react"), []);
  const after = `import { h } from "./a-helpers.js";\nimport z from "zod";`;
  assert.deepEqual(importedCreated("src/x/a.ts", after, ["src/x/a-helpers.ts", "src/x/other.ts"]), ["src/x/a-helpers.ts"]);
  assert.deepEqual(importedCreated("src/x/a.ts", after, ["src/x/a-helpers.test.ts"]), []);
  assert.deepEqual(importedCreated("src/x/a.ts", null, ["src/x/a-helpers.ts"]), []);
});

test("structural rule: the three parts", () => {
  const before = { functions: 4, longest: 40, ccMax: 12, depthMax: 3 };
  assert.ok(structural({ before, after: { ...before, functions: 5, longest: 35 } }).extractFunction);
  assert.ok(!structural({ before, after: { ...before, functions: 5, longest: 36 } }).extractFunction);
  assert.ok(structural({ before, after: { ...before, functions: 3, longest: 30 }, createdFunctions: 2 }).extractFunction);
  assert.ok(!structural({ before, after: { ...before, longest: 20 } }).extractFunction);
  assert.ok(structural({ before, after: before, imported: ["src/b.ts"] }).extractModule);
  assert.ok(structural({ before, after: { ...before, ccMax: 9 } }).flatten);
  assert.ok(!structural({ before, after: { ...before, ccMax: 10 } }).flatten);
  assert.ok(structural({ before, after: { ...before, depthMax: 2 } }).flatten);
  const none = structural({ before, after: before });
  assert.ok(!none.any);
  assert.ok(!structural({ before, after: null }).any);
});

test("diff counts and added paths", () => {
  const numstat = "3\t2\tsrc/a.ts\n10\t0\tsrc/a-helpers.ts\n-\t-\timg.png\n";
  assert.deepEqual(diffCounts(numstat, "src/a.ts"), { lines_target: 5, lines_outside: 10, files_touched: 3 });
  assert.deepEqual(addedPaths("M\tsrc/a.ts\nA\tsrc/a-helpers.ts\nD\tsrc/old.ts"), ["src/a-helpers.ts"]);
});

test("harness error: failed process or no successful result, never a timeout", () => {
  const ok = '{"type":"system"}\n{"type":"result","is_error":false,"num_turns":3}\n';
  assert.equal(harnessError({ timedOut: false, exitCode: 0, stream: ok }), false);
  assert.equal(harnessError({ timedOut: false, exitCode: 1, stream: ok }), true);
  assert.equal(harnessError({ timedOut: false, exitCode: 0, stream: '{"type":"system"}\n' }), true);
  assert.equal(harnessError({ timedOut: false, exitCode: 0, stream: '{"type":"result","is_error":true}\n' }), true);
  assert.equal(harnessError({ timedOut: true, exitCode: null, stream: "" }), false);
});

test("csv quoting", () => {
  assert.equal(toCsv([{ a: 'x,"y"', b: null }], ["a", "b"]), 'a,b\n"x,""y""",\n');
});

test("audit: 20 per class seeded, all of a class with fewer, answers parsed strictly", async () => {
  const { draw, parseAnswers, header } = await import("./h15-audit.mjs");
  const runs = Array.from({ length: 120 }, (_, i) => ({ file_id: `h15-${Math.floor(i / 2)}`, prompt: i % 2 ? "P" : "G", structural: i < 30 ? 1 : 0 }));
  const d = draw(runs);
  assert.equal(d.length, 40);
  assert.equal(d.filter((x) => x.rule === 1).length, 20);
  assert.deepEqual(d, draw([...runs].reverse()));
  assert.deepEqual(d.map((x) => x.item), Array.from({ length: 40 }, (_, i) => i + 1));
  const few = draw(runs.map((r, i) => ({ ...r, structural: i < 12 ? 1 : 0 })));
  assert.equal(few.filter((x) => x.rule === 1).length, 12);
  assert.equal(few.length, 32);
  assert.deepEqual([...parseAnswers("| item | answer |\n|---|---|\n| 1 | Y |\n| 2 | N |\n", [1, 2])], [[1, "Y"], [2, "N"]]);
  assert.equal(parseAnswers("| 1 | Y |\n", [1, 2]), null);
  assert.equal(parseAnswers("| 1 | Y |\n| 1 | N |\n", [1]), null);
  assert.ok(header(1, 10).trimEnd().endsWith("Answer from the text only; do not use tools or search."));
});
