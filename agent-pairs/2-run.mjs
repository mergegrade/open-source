// X1 step 2: the pilot trials, in the seeded order of x1.schedule. Each trial gets a fresh
// history-free snapshot (the messy file written over the clean one on the messy side), one
// headless Claude Code run on the task, then the hidden test, the type check and the full suite.
// Resumable: trials already in pilot.csv are skipped. Raw runs go to runs/<id>.jsonl.
//   node 2-run.mjs <mergegrade-app clone with node_modules> [limit]
import { appendFileSync, copyFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { formatCsv, readCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { claude, ensureDir, git, passes, snapshot } from "./harness.mjs";
import { runIfMain } from "./main.mjs";
import { PAIRS, editedLines, runCost, schedule } from "./x1.mjs";

const CSV = "pilot.csv";
const HIDDEN = "test/x1-hidden.test.ts";
const EMPTY_COST = { inputTokens: 0, outputTokens: 0, turns: 0, reads: 0, revisits: 0, edits: 0, toolCalls: 0, durationMs: 0, costUsd: 0, error: 1 };

/** The prompt an agent gets: the task text and the finishing instruction, the same on both sides. */
export const taskPrompt = (task) => `${task.trim()}\n\nWhen you are done, \`npm test\` and \`npm run typecheck\` must pass.`;

function costOf(stream) {
  try {
    return runCost(stream);
  } catch (err) {
    if (err instanceof StudyError) return EMPTY_COST;
    throw err;
  }
}

function trial(appDir, t, work) {
  const overrides = t.side === "messy" ? { [t.path]: readFileSync(join("pairs", t.pair, "messy.ts"), "utf8") } : {};
  const dir = snapshot(appDir, join(work, "run"), overrides);
  const { stream, ok } = claude(taskPrompt(readFileSync(join("tasks", t.task, "task.md"), "utf8")), dir);
  writeFileSync(join(ensureDir("runs"), `${t.id}.jsonl`), stream);
  const cost = costOf(stream);
  copyFileSync(join("tasks", t.task, "hidden.test.ts"), join(dir, HIDDEN));
  git(dir, "add", "-A");
  return {
    order: t.order, id: t.id, pair: t.pair, task: t.task, side: t.side, rep: t.rep,
    harnessError: ok && !cost.error ? 0 : 1,
    passed: passes("npx", ["vitest", "run", HIDDEN], dir) && passes("npm", ["run", "typecheck", "--silent"], dir) ? 1 : 0,
    suitePassed: passes("npm", ["test", "--silent"], dir) ? 1 : 0,
    editedLines: editedLines(git(dir, "diff", "--cached", "--numstat", "HEAD")),
    ...cost,
  };
}

function append(row) {
  const text = formatCsv([row]);
  if (existsSync(CSV)) appendFileSync(CSV, text.slice(text.indexOf("\n") + 1));
  else writeFileSync(CSV, text);
}

runIfMain(import.meta.url, async () => {
  const appDir = process.argv[2];
  if (!appDir) throw new StudyError("-", "usage: node 2-run.mjs <mergegrade-app clone> [limit]");
  const ready = new Set(PAIRS.filter((p) => existsSync(join("pairs", p.id, "messy.ts"))).map((p) => p.id));
  const done = new Set(existsSync(CSV) ? readCsv(CSV).map((r) => r.id) : []);
  const todo = schedule().filter((t) => ready.has(t.pair) && !done.has(t.id)).slice(0, Number(process.argv[3] ?? Infinity));
  const work = ensureDir(join(process.cwd(), "work"));
  for (const t of todo) {
    const row = trial(appDir, t, work);
    append(row);
    console.log(`${t.order} ${t.id}: passed ${row.passed}, input ${row.inputTokens}, revisits ${row.revisits}, ${Math.round(row.durationMs / 1000)}s${row.harnessError ? " (harness error)" : ""}`);
  }
});
