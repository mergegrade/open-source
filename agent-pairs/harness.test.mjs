import assert from "node:assert/strict";
import { test } from "node:test";
import { degradePrompt } from "./1-make-pairs.mjs";
import { taskPrompt } from "./2-run.mjs";

test("degradePrompt states the size, comment and export rules and appends earlier failures", () => {
  const p = degradePrompt("src/a.ts", "// c\nexport const a = 1;\n");
  assert.match(p, /2 lines within ±10%/);
  assert.match(p, /1 comment lines within ±10%/);
  assert.match(p, /every exported name/);
  assert.match(degradePrompt("src/a.ts", "x\n", ["lines 1 vs 5"]), /earlier attempt failed these checks: lines 1 vs 5/);
});

test("taskPrompt adds the same finishing line on both sides", () => {
  assert.equal(taskPrompt("Do X.\n"), "Do X.\n\nWhen you are done, `npm test` and `npm run typecheck` must pass.");
});
