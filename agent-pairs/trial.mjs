// One X1 trial, shared by the pilot (2-run.mjs), calibration (5-calibrate.mjs) and the main runs
// (6-main.mjs): a fresh history-free snapshot of the pair's repository (the generated file
// written over the original on its side), one headless Claude Code run on the task, then the
// hidden test, the type check and the full suite. Raw runs go to <runsDir>/<id>.jsonl.
import { appendFileSync, copyFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { formatCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { claude, ensureDir, git, passes, passesAll, snapshot } from "./harness.mjs";
import { editedLines, generatedSide, runCost, variantFile } from "./x1.mjs";

const EMPTY_COST = { inputTokens: 0, outputTokens: 0, turns: 0, reads: 0, revisits: 0, edits: 0, toolCalls: 0, durationMs: 0, costUsd: 0, error: 1 };
const PILOT_FINISH = "`npm test` and `npm run typecheck` must pass.";

/** The prompt an agent gets: the task text and the repository's finishing line, the same on
 *  both sides. */
export const taskPrompt = (task, finish = PILOT_FINISH) => `${task.trim()}\n\nWhen you are done, ${finish}`;

/** Where a task's hidden test is kept: tasks/<id>/hidden.test.<ext of the repository's hidden test>. */
export const hiddenSource = (pair, task) => join("tasks", task, `hidden.test.${pair.hidden.split(".test.")[1]}`);

/** The files written over the base commit on one side of a pair. */
export function overridesFor(pair, side) {
  if (side !== generatedSide(pair)) return {};
  return { [pair.path]: readFileSync(join("pairs", pair.id, variantFile(pair)), "utf8") };
}

function costOf(stream) {
  try {
    return runCost(stream);
  } catch (err) {
    if (err instanceof StudyError) return EMPTY_COST;
    throw err;
  }
}

/** Run trial `t` ({ id, order, task, side, rep }) of `pair`; returns its CSV row. The raw run
 *  goes to <runsDir>/<runName>.jsonl (a retry gets its own name, so failed attempts are kept). */
export function runTrial(pair, t, work, runsDir = "runs", runName = t.id) {
  // X1_RUN_DIR lets calibration runs (not data) proceed in parallel processes.
  const dir = snapshot(pair, join(work, process.env.X1_RUN_DIR ?? "run"), overridesFor(pair, t.side));
  const { stream, ok } = claude(taskPrompt(readFileSync(join("tasks", t.task, "task.md"), "utf8"), pair.finish), dir, { bash: pair.bash, env: pair.env });
  writeFileSync(join(ensureDir(runsDir), `${runName}.jsonl`), stream);
  const cost = costOf(stream);
  copyFileSync(hiddenSource(pair, t.task), join(dir, pair.hidden));
  git(dir, "add", "-A");
  return {
    order: t.order, id: t.id, pair: pair.id, task: t.task, side: t.side, rep: t.rep,
    harnessError: ok && !cost.error ? 0 : 1,
    passed: passes(...splitCmd(pair.hiddenRun(pair.hidden)), dir, undefined, pair.env) && passesAll(pair.typecheck, dir, pair.env) ? 1 : 0,
    suitePassed: passesAll(pair.test, dir, pair.env) ? 1 : 0,
    editedLines: editedLines(git(dir, "diff", "--cached", "--numstat", "HEAD")),
    ...cost,
  };
}

const splitCmd = ([cmd, ...args]) => [cmd, args];

/** Append one row to a CSV, writing the header first when the file is new. */
export function appendRow(csv, row) {
  const text = formatCsv([row]);
  if (existsSync(csv)) appendFileSync(csv, text.slice(text.indexOf("\n") + 1));
  else writeFileSync(csv, text);
}
