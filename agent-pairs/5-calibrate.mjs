// X1 step 5 (Amendment 1): one calibration run per main task on the clean side. A task whose run
// uses fewer than MIN_CALIBRATION_TURNS turns is replaced before any main run (logged in
// calibration.md by hand). Calibration runs are not data: they go to calibration.csv and
// calibration/<task>.jsonl, never into main.csv. Resumable.
//   node 5-calibrate.mjs [task ids...]
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { readCsv } from "./csv.mjs";
import { ensureDir } from "./harness.mjs";
import { runIfMain } from "./main.mjs";
import { appendRow, hiddenSource, runTrial } from "./trial.mjs";
import { MAIN_PAIRS, MIN_CALIBRATION_TURNS } from "./x1.mjs";

const CSV = "calibration.csv";

/** Calibration verdict for a run row: keep, or replace (too few turns) or check (no pass or a
 *  harness error, which does not replace a task by the rule but needs a look). */
export function calibrationVerdict(row) {
  if (Number(row.harnessError) === 1) return "check: harness error";
  if (Number(row.turns) < MIN_CALIBRATION_TURNS) return "replace: fewer than 3 turns";
  if (Number(row.passed) !== 1) return "check: did not pass";
  return "keep";
}

/** First 8 hex digits of the SHA-256 of a task's text and hidden test. */
export const taskHash = (pair, task) => createHash("sha256").update(readFileSync(join("tasks", task, "task.md"))).update(readFileSync(hiddenSource(pair, task))).digest("hex").slice(0, 8);

runIfMain(import.meta.url, async () => {
  const ids = process.argv.slice(2);
  // A replaced task keeps its id (its old files move to tasks-replaced/); the run id carries a
  // hash of the task's files, so a replacement gets its own calibration run.
  const done = new Set(existsSync(CSV) ? readCsv(CSV).map((r) => r.id) : []);
  const work = ensureDir(join(process.cwd(), "work"));
  let order = done.size;
  for (const pair of MAIN_PAIRS) for (const task of pair.tasks) {
    if (ids.length && !ids.includes(task) && !ids.includes(pair.id)) continue;
    const t = { id: `${task}-calibration-${taskHash(pair, task)}`, order: ++order, task, side: "clean", rep: 0 };
    if (done.has(t.id)) continue;
    const row = runTrial(pair, t, work, "calibration");
    row.verdict = calibrationVerdict(row);
    appendRow(CSV, row);
    console.log(`${task}: ${row.turns} turns, passed ${row.passed}, input ${row.inputTokens}, ${Math.round(row.durationMs / 1000)}s -> ${row.verdict}`);
  }
});
