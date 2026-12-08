// X1 step 4 (Amendment 1): check the main experiment's tasks before any run. For every task and
// both sides of its pair: the hidden test fails on the base; with the side's reference change
// (tasks/<id>/reference-<side>.patch) the hidden test and the type check pass; the reference
// changes at least 15 lines in at least 2 functions of the pair file. The task text should not
// name a function the reference changes (exported entry points excepted). Writes tasks-check.csv.
//   node 4-check-tasks.mjs [task ids...]
import { copyFileSync, existsSync, readFileSync, rmSync } from "node:fs";
import { join, resolve } from "node:path";
import { readCsv, writeCsv } from "./csv.mjs";
import { ensureDir, git, passes, passesAll, snapshot } from "./harness.mjs";
import { runIfMain } from "./main.mjs";
import { appendRow, hiddenSource, overridesFor } from "./trial.mjs";
import { MAIN_PAIRS, exportedNames, namedFunctions, referenceProblems, referenceShape } from "./x1.mjs";

/** One side of one task: the checks above, as a CSV row with its problems. */
export function checkSide(pair, task, side, work) {
  const dir = snapshot(pair, join(work, `check-${task}`), overridesFor(pair, side));
  const before = readFileSync(join(dir, pair.path), "utf8");
  copyFileSync(hiddenSource(pair, task), join(dir, pair.hidden));
  const [cmd, ...args] = pair.hiddenRun(pair.hidden);
  const hidden = () => passes(cmd, args, dir, undefined, pair.env);
  const problems = [];
  const failsOnBase = !hidden();
  if (!failsOnBase) problems.push("hidden test passes on the base");
  const patch = resolve("tasks", task, `reference-${side}.patch`);
  if (!existsSync(patch)) return { task, side, failsOnBase: Number(failsOnBase), refPasses: 0, typesPass: 0, suitePasses: 0, refLines: 0, refFunctions: "", problems: [...problems, `no ${patch}`].join("; ") };
  git(dir, "apply", patch);
  const after = readFileSync(join(dir, pair.path), "utf8");
  const refPasses = hidden();
  const typesPass = passesAll(pair.typecheck, dir, pair.env);
  const suitePasses = passesAll(pair.test, dir, pair.env);
  if (!refPasses) problems.push("hidden test fails with the reference");
  if (!typesPass) problems.push("type check fails with the reference");
  const other = git(dir, "diff", "--name-only").split("\n").filter((f) => f && f !== pair.path);
  if (other.length) problems.push(`reference changes other files: ${other.join(" ")}`);
  const shape = referenceShape(before, after, git(dir, "diff", "-U0", "--", pair.path));
  problems.push(...referenceProblems(shape));
  const exported = new Set(exportedNames(before));
  const named = namedFunctions(readFileSync(join("tasks", task, "task.md"), "utf8"), shape.functions.filter((f) => !exported.has(f)));
  if (named.length) problems.push(`task text names ${named.join(", ")}`);
  return { task, side, failsOnBase: Number(failsOnBase), refPasses: Number(refPasses), typesPass: Number(typesPass), suitePasses: Number(suitePasses), refLines: shape.lines, refFunctions: shape.functions.join(" "), problems: problems.join("; ") };
}

const CSV = "tasks-check.csv";
const writeCsvRows = (rows) => (rows.length ? writeCsv(CSV, rows) : rmSync(CSV, { force: true }));

runIfMain(import.meta.url, async () => {
  // Resumable: rows already in tasks-check.csv (from this checker version) are kept; a task id
  // given on the command line is checked again.
  const ids = process.argv.slice(2);
  const work = ensureDir(join(process.cwd(), "work"));
  const kept = (existsSync(CSV) ? readCsv(CSV) : []).filter((r) => !ids.includes(r.task));
  const done = new Set(kept.map((r) => `${r.task}/${r.side}`));
  writeCsvRows(kept);
  for (const pair of MAIN_PAIRS) for (const task of pair.tasks) {
    if (ids.length && !ids.includes(task) && !ids.includes(pair.id)) continue;
    for (const side of ["clean", "messy"]) {
      if (done.has(`${task}/${side}`)) continue;
      const row = checkSide(pair, task, side, work);
      appendRow(CSV, row);
      console.log(`${task} ${side}: ${row.problems || "ok"} (${row.refLines} lines; ${row.refFunctions})`);
    }
  }
});
