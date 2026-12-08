// X1 step 6 (Amendment 1): the main runs. 12 pairs × 4 tasks × 2 sides × MAIN_REPS (5) = 480
// trials, in the seeded order of x1.schedule(MAIN_PAIRS, MAIN_REPS, MAIN_SEED), one at a time
// (see trial.mjs). Resumable: trials already in main.csv are skipped. Raw runs go to
// runs-main/<id>.jsonl. Refuses to start unless every pair is built and tasks-check.csv shows
// every task ok on both sides.
//   node 6-main.mjs [limit]
import { existsSync } from "node:fs";
import { join } from "node:path";
import { readCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { ensureDir } from "./harness.mjs";
import { runIfMain } from "./main.mjs";
import { appendRow, runTrial } from "./trial.mjs";
import { MAIN_PAIRS, MAIN_REPS, MAIN_SEED, schedule, variantFile } from "./x1.mjs";

const CSV = "main.csv";

/** Why the main runs may not start yet, or []. */
export function readiness(pairs, checks, exists) {
  const out = [];
  for (const p of pairs) if (!exists(join("pairs", p.id, variantFile(p)))) out.push(`pair ${p.id} is not built`);
  const ok = new Set(checks.filter((r) => !r.problems).map((r) => `${r.task}/${r.side}`));
  for (const p of pairs) for (const t of p.tasks) for (const side of ["clean", "messy"]) if (!ok.has(`${t}/${side}`)) out.push(`task ${t} (${side}) is not checked ok`);
  return out;
}

/** At most this many re-runs of a trial after a harness error. */
export const MAX_RETRIES = 2;

/** Attempts so far per trial id, and whether the latest one was a harness error. */
export function attemptsOf(rows) {
  const out = new Map();
  for (const r of rows) out.set(r.id, { attempts: (out.get(r.id)?.attempts ?? 0) + 1, harnessError: Number(r.harnessError) === 1 });
  return out;
}

/** The trials still to run, in schedule order, each with the attempt number it is on. A trial
 *  is finished once an attempt had no harness error or it has had 1 + MAX_RETRIES attempts. */
export function remaining(rows, limit = Infinity) {
  const seen = attemptsOf(rows);
  return schedule(MAIN_PAIRS, MAIN_REPS, MAIN_SEED)
    .filter((t) => {
      const s = seen.get(t.id);
      return !s || (s.harnessError && s.attempts < 1 + MAX_RETRIES);
    })
    .map((t) => ({ ...t, attempt: (seen.get(t.id)?.attempts ?? 0) + 1 }))
    .slice(0, limit);
}

runIfMain(import.meta.url, async () => {
  const problems = readiness(MAIN_PAIRS, existsSync("tasks-check.csv") ? readCsv("tasks-check.csv") : [], existsSync);
  if (problems.length) throw new StudyError("6-main", `not ready: ${problems.slice(0, 5).join("; ")}${problems.length > 5 ? ` (+${problems.length - 5} more)` : ""}`);
  const pairs = new Map(MAIN_PAIRS.map((p) => [p.id, p]));
  const rows = existsSync(CSV) ? readCsv(CSV) : [];
  const work = ensureDir(join(process.cwd(), "work"));
  for (const t of remaining(rows, Number(process.argv[2] ?? Infinity))) {
    const runName = t.attempt === 1 ? t.id : `${t.id}-attempt${t.attempt}`;
    const row = { ...runTrial(pairs.get(t.pair), t, work, "runs-main", runName), repo: t.repo, direction: pairs.get(t.pair).direction, attempt: t.attempt };
    appendRow(CSV, row);
    console.log(`${t.order}/480 ${t.id}${t.attempt > 1 ? ` (attempt ${t.attempt})` : ""}: passed ${row.passed}, input ${row.inputTokens}, turns ${row.turns}, ${Math.round(row.durationMs / 1000)}s${row.harnessError ? " (harness error)" : ""}`);
  }
});
