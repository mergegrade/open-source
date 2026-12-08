// X1 step 2: the pilot trials, in the seeded order of x1.schedule (see trial.mjs for one trial).
// Resumable: trials already in pilot.csv are skipped. Raw runs go to runs/<id>.jsonl.
//   node 2-run.mjs <mergegrade-app clone with node_modules> [limit]
import { existsSync } from "node:fs";
import { join } from "node:path";
import { readCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { ensureDir } from "./harness.mjs";
import { runIfMain } from "./main.mjs";
import { appendRow, runTrial } from "./trial.mjs";
import { PAIRS, schedule } from "./x1.mjs";

export { taskPrompt } from "./trial.mjs";

const CSV = "pilot.csv";

runIfMain(import.meta.url, async () => {
  const appDir = process.argv[2];
  if (!appDir) throw new StudyError("-", "usage: node 2-run.mjs <mergegrade-app clone> [limit]");
  const pairs = new Map(PAIRS.map((p) => [p.id, { ...p, dir: appDir }]));
  const ready = new Set(PAIRS.filter((p) => existsSync(join("pairs", p.id, "messy.ts"))).map((p) => p.id));
  const done = new Set(existsSync(CSV) ? readCsv(CSV).map((r) => r.id) : []);
  const todo = schedule().filter((t) => ready.has(t.pair) && !done.has(t.id)).slice(0, Number(process.argv[3] ?? Infinity));
  const work = ensureDir(join(process.cwd(), "work"));
  for (const t of todo) {
    const row = runTrial(pairs.get(t.pair), t, work);
    appendRow(CSV, row);
    console.log(`${t.order} ${t.id}: passed ${row.passed}, input ${row.inputTokens}, revisits ${row.revisits}, ${Math.round(row.durationMs / 1000)}s${row.harnessError ? " (harness error)" : ""}`);
  }
});
