// Needs the analyzer checkout (H15_ANALYZER, default ../../analyzer-deploy); skipped without it.
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { ANALYZER, measures } from "./h15-io.mjs";
import { structuralOf } from "./h15-structural.mjs";

const skip = !existsSync(join(ANALYZER, "node_modules/eslint"));
const dir = mkdtempSync(join(tmpdir(), "h15-"));
const body = (n) => Array.from({ length: n }, (_, i) => `  total += ${i};`).join("\n");
const before = `export function run(xs: number[]) {
  let total = 0;
  for (const x of xs) {
    if (x > 0) {
      if (x % 2) {
        total += x;
      }
    }
  }
${body(10)}
  return total;
}
`;
const after = `const odd = (x: number) => x > 0 && x % 2 === 1;
export function run(xs: number[]) {
  let total = 0;
  for (const x of xs) if (odd(x)) total += x;
  return total + tail();
}
function tail() {
  let total = 0;
${body(10)}
  return total;
}
`;

test("measures: functions, longest, cognitive complexity, depth", { skip }, async () => {
  const m = await measures(dir, "src/a.ts", before);
  assert.equal(m.functions, 1);
  assert.ok(m.longest >= 18);
  assert.ok(m.ccMax >= 6);
  assert.equal(m.depthMax, 3);
  assert.equal(await measures(dir, "src/a.ts", "export const = ;"), null);
});

test("structuralOf: extract function and flatten on a rewrite; extract module on a new import", { skip }, async () => {
  const s = await structuralOf({ dir, path: "src/a.ts", beforeText: before, afterText: after, created: {} });
  assert.ok(s.extractFunction && s.flatten && !s.extractModule && s.any);
  const m = await structuralOf({ dir, path: "src/a.ts", beforeText: before, afterText: `import { x } from "./a-parts";\n${before}`, created: { "src/a-parts.ts": "export const x = () => 1;\n" } });
  assert.ok(m.extractModule && !m.extractFunction && !m.flatten);
  const same = await structuralOf({ dir, path: "src/a.ts", beforeText: before, afterText: before, created: {} });
  assert.ok(!same.any);
});

test("prompt P is fixPrompt's text for the combined record, with the analyzer's findings, then the footer", { skip: !existsSync(join(process.env.H15_APP ?? join(import.meta.dirname, "../../app-v6e"), "node_modules/tsx")) }, async () => {
  const { promptFor } = await import("./h15-prompt.mjs");
  const criteria = { cohesion: 2.4, analysability: 3.1, naming: 4.2, error_handling: 3.0, types: 4.5, testability: 3.9, comments: 4.0, dead_code: 4.6, file_length: 5, unchecked_casts: 5 };
  const f = { repo: "hono", path: "src/a.ts", score: 58.2, engineLines: 210, criteria, castLines: [], issues: [{ rule: "sonarjs/cognitive-complexity", line: 12, message: "Refactor this function to reduce its Cognitive Complexity from 22 to the 15 allowed." }] };
  const p = await promptFor(f, "P");
  assert.ok(p.text.startsWith("Improve the code quality of the files below without changing their behaviour."));
  assert.ok(p.text.includes("src/a.ts (D 58.2)"));
  assert.ok(p.text.includes("Evidence: line 12: Refactor this function"));
  assert.ok(p.text.endsWith("Keep every exported name and signature of this file. Change other files only as far as this file's change needs it.\n`npm test`, `npx tsc --noEmit -p tsconfig.build.json` and `npx tsc --noEmit -p tsconfig.spec.json` must pass."));
  assert.deepEqual(p.named, ["cohesion", "error_handling", "analysability"]);
  const g = await promptFor(f, "G");
  assert.deepEqual(g.named, []);
  assert.ok(g.text.includes("\n\nsrc/a.ts\n\n"));
});
