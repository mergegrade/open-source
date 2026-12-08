import assert from "node:assert/strict";
import { test } from "node:test";
import { editedLines, exportedNames, pairProblems, passTable, pilotGates, pilotMarkdown, pilotSummary, runCost, schedule, shape } from "./x1.mjs";

const CLEAN = ["// a comment", "export const a = 1;", "export function b() {", "  return a;", "}", "/** doc */", "export interface C { x: number }", "const d = 2;", "export type E = string;", "export { d };"].join("\n");

test("shape counts lines and comment lines", () => {
  assert.deepEqual(shape(CLEAN + "\n"), { lines: 10, comments: 2 });
});

test("exportedNames lists declared exports", () => {
  assert.deepEqual(exportedNames(CLEAN), ["C", "E", "a", "b"]);
});

test("pairProblems enforces size, comments, exports and the score gap", () => {
  assert.deepEqual(pairProblems(CLEAN, CLEAN), []);
  assert.match(pairProblems(CLEAN, CLEAN + "\nx\ny\nz").join(), /lines 10 vs 13/);
  assert.match(pairProblems(CLEAN, CLEAN.replace("export const a", "export const z")).join(), /exported names differ/);
  assert.match(pairProblems(CLEAN, CLEAN, { clean: 85, messy: 80 }).join(), /score gap 5.0 < 10/);
  assert.deepEqual(pairProblems(CLEAN, CLEAN, { clean: 85, messy: 70 }), []);
});

test("schedule covers every cell once per rep, in a reproducible order", () => {
  const a = schedule();
  assert.equal(a.length, 54);
  assert.equal(new Set(a.map((t) => t.id)).size, 54);
  assert.deepEqual(a.map((t) => t.id), schedule().map((t) => t.id));
  assert.notDeepEqual(a.slice(0, 6).map((t) => t.task), ["A1", "A1", "A1", "A1", "A1", "A1"]);
});

const STREAM = [
  { type: "system", subtype: "init" },
  { type: "assistant", message: { content: [{ type: "tool_use", name: "Read", input: { file_path: "/w/a.ts" } }, { type: "text", text: "x" }] } },
  { type: "assistant", message: { content: [{ type: "tool_use", name: "Read", input: { file_path: "/w/a.ts" } }, { type: "tool_use", name: "Edit", input: {} }] } },
  { type: "assistant", message: { content: [{ type: "tool_use", name: "Bash", input: { command: "npm test" } }] } },
  { type: "result", is_error: false, num_turns: 4, duration_ms: 1200, total_cost_usd: 0.12, usage: { input_tokens: 10, cache_creation_input_tokens: 100, cache_read_input_tokens: 1000, output_tokens: 50 } },
].map((e) => JSON.stringify(e)).join("\n");

test("runCost reads tokens, reads, revisits and edits", () => {
  assert.deepEqual(runCost(STREAM), { inputTokens: 1110, outputTokens: 50, turns: 4, reads: 2, revisits: 1, edits: 1, toolCalls: 4, durationMs: 1200, costUsd: 0.12, error: 0 });
  assert.throws(() => runCost('{"type":"system"}'), /no result line/);
});

test("editedLines skips the hidden test and binary files", () => {
  assert.equal(editedLines("3\t1\tsrc/a.ts\n10\t0\ttest/x1-hidden.test.ts\n-\t-\tlogo.png\n2\t2\tsrc/b.ts\n"), 8);
});

function rows() {
  const out = [];
  for (const task of ["A1", "A2", "B1"]) for (const side of ["clean", "messy"]) for (let rep = 1; rep <= 3; rep++) {
    const k = side === "messy" ? 1.2 : 1;
    out.push({ task, side, rep, harnessError: 0, passed: task === "B1" && side === "messy" ? 0 : 1, inputTokens: Math.round(100000 * k * (1 + rep / 100)), outputTokens: 500, turns: 10, reads: 5, revisits: side === "messy" ? 3 : 1, edits: 2, editedLines: 10, durationMs: 60000 });
  }
  return out;
}

test("pilotSummary finds a messy/clean ratio near the built-in 1.2", () => {
  const s = pilotSummary(rows()).find((x) => x.key === "inputTokens");
  assert.ok(Math.abs(s.ratio - 1.2) < 0.01, String(s.ratio));
  assert.equal(s.tasks, 3);
});

test("passTable and gates read pass counts and harness errors", () => {
  const r = rows();
  assert.deepEqual(passTable(r).find((t) => t.task === "B1"), { task: "B1", clean: { passed: 3, runs: 3 }, messy: { passed: 0, runs: 3 } });
  assert.equal(pilotGates(r).go, true);
  const broken = r.map((x, i) => (i < 3 ? { ...x, harnessError: 1 } : x));
  assert.equal(pilotGates(broken).go, false);
  const dead = r.map((x) => (x.task === "A2" ? { ...x, passed: 0 } : x));
  assert.deepEqual(pilotGates(dead).deadTasks, ["A2"]);
});

test("pilotMarkdown prints the tables and the gate line", () => {
  const md = pilotMarkdown(rows());
  assert.match(md, /\| inputTokens \| 3 \| 1\.2/);
  assert.match(md, /Go for the main experiment/);
});
