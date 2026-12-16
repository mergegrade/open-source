import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { r6Footer } from "./r6-lib.mjs";
import { agentCost, keptCells, plainPrompt, promptedFiles, setupDifferences } from "./s2-lib.mjs";

test("the two first paragraphs are the preregistration's, letter for letter", () => {
  const blocks = [...readFileSync(new URL("PREREGISTRATION-S2.md", import.meta.url), "utf8").matchAll(/```\n([^`]+)\n```/g)].map((m) => m[1]);
  assert.equal(plainPrompt("G", ["a.ts"], "F").split("\n")[0], blocks[0]);
  assert.equal(plainPrompt("GT", ["a.ts"], "F").split("\n")[0], blocks[1]);
});
test("a plain prompt is the paragraph, the paths one per line, the footer", () => {
  const footer = r6Footer(["a.test.ts"], true);
  const [, ...rest] = plainPrompt("G", ["b.ts", "a.ts"], footer).split("\n");
  assert.equal(rest.join("\n"), `\nb.ts\na.ts\n\n${footer}`);
});
test("only targets with a section of their own in C's prompt, in the task's order", () => {
  assert.deepEqual(promptedFiles(["b.ts", "c.ts", "a.ts"], "x\na.ts (40/100)\n- c.ts (no)\nb.ts (50/100)\nb.tsx (1)"), ["b.ts", "a.ts"]);
});
test("cost adds cleanup and task and passes over empty cells", () => {
  assert.equal(agentCost([{ cost_usd: 0.5, cleanup_cost_usd: "" }, { cost_usd: "0.25", cleanup_cost_usd: 1 }]), 1.75);
});
test("set-up differences leave out the date", () => {
  assert.deepEqual(setupDifferences({ date: 1, node: "a" }, { date: 2, node: "a" }), []);
  assert.deepEqual(setupDifferences({ node: "a" }, { node: "b" }), ["node: a → b"]);
});
test("kept cells sum the files and keep path:name", () => {
  const none = { count: 0, names: [] };
  const cells = keptCells({ exports: [{ path: "a.ts", base: 3, same: 1, removed: { count: 1, names: ["x"] }, changed: { count: 1, names: ["y"] }, unverified: none },
    { path: "b.ts", base: 2, same: 2, removed: none, changed: none, unverified: none }], tests: null, notCompared: ["c.py"], ms: 7 });
  assert.deepEqual([cells.files, cells.exports_base, cells.exports_same, cells.exports_removed, cells.removed_names, cells.changed_names, cells.not_compared], [2, 5, 3, 1, "a.ts:x", "a.ts:y", 1]);
});
