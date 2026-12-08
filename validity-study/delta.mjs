// H6, the "drop" hypothesis: a pull request that lowers a file's score leads to more later bug
// fixes on that file than one that raises it. The predictor is the change in the same file's
// score across the pull request (after minus before), so the file's size, which confounded M2,
// cancels out. Logic only: 14-deltas.mjs does the I/O.
import { fileKey, FIX_MESSAGE } from "./study.mjs";
import { logistic, normalPValue } from "./stats.mjs";
import { StudyError } from "./errors.mjs";

export const DAY = 86_400_000;
export const WINDOW_DAYS = 90;
/** A move of at least this many points counts as a drop or a rise; smaller ones are noise. */
export const STEP = 2;
const CODE = /\.(m?[jt]sx?|cjs|py)$/i;

/** A window of WINDOW_DAYS days before or after `iso`, as GitHub commits-list query values. */
export function windowAround(iso, side) {
  const t = Date.parse(iso);
  if (Number.isNaN(t)) throw new StudyError("H6", `bad merge time ${iso}`);
  const other = new Date(t + (side === "after" ? 1 : -1) * WINDOW_DAYS * DAY).toISOString();
  return side === "after" ? { since: new Date(t + 1000).toISOString(), until: other } : { since: other, until: new Date(t - 1000).toISOString() };
}

/** The graded files a pull request changed in place: same path before and after, code only. */
export function changedFiles(prFiles, touched) {
  return prFiles.filter((f) => f.status === "modified" && touched.has(f.filename) && CODE.test(f.filename));
}

/** One row per file, from the earliest merged pull request that changed it: later pull requests
 *  would start from a state the earlier one already shaped. */
export function firstChanges(candidates) {
  const byFile = new Map();
  for (const c of [...candidates].sort((a, b) => a.mergedAt.localeCompare(b.mergedAt))) {
    const key = fileKey(c);
    if (!byFile.has(key)) byFile.set(key, c);
  }
  return [...byFile.values()];
}

/** Fix commits among the messages, not counting the pull request's own merge commit. */
export const fixCount = (messages) => messages.filter((m) => FIX_MESSAGE.test(m)).length;

/** deltas.csv rows as numbers, scored on both sides only. */
export function toDeltaFiles(rows) {
  return rows.flatMap((r) => {
    if (r.before === "" || r.after === "") return [];
    const before = Number(r.before);
    const after = Number(r.after);
    return [{
      repo: r.repo,
      before,
      delta: after - before,
      fixed: Number(r.fixes) > 0 ? 1 : 0,
      logLines: Math.log(Math.max(1, Number(r.linesAfter))),
      logChurn: Math.log1p(Number(r.additions) + Number(r.deletions)),
      logPrior: Math.log1p(Number(r.priorCommits)),
    }];
  });
}

/** The pre-named tests. Each holds log lines after, log churn of the change, log prior-90-day
 *  commits and the repository. The first is the primary one. */
export const DELTA_TESTS = [
  { label: "★ Score change, per −10 points", value: (f) => -f.delta / 10 },
  { label: `Dropped ≥${STEP} points vs not`, value: (f) => (f.delta <= -STEP ? 1 : 0) },
  { label: `Dropped ≥${STEP} vs rose ≥${STEP} points`, value: (f) => (f.delta <= -STEP ? 1 : 0), keep: (f) => Math.abs(f.delta) >= STEP },
  { label: "Score change, also holding the score before", value: (f) => -f.delta / 10, extra: (f) => [f.before / 10] },
];

function fit(files, test) {
  const repos = [...new Set(files.map((f) => f.repo))].sort();
  const extra = test.extra ?? (() => []);
  const X = files.map((f) => [test.value(f), ...extra(f), f.logLines, f.logChurn, f.logPrior, ...repos.slice(1).map((r) => (f.repo === r ? 1 : 0))]);
  const [, e] = logistic(X, files.map((f) => f.fixed));
  return { n: files.length, fixes: files.filter((f) => f.fixed).length, or: Math.exp(e.coef), low: Math.exp(e.coef - 1.96 * e.se), high: Math.exp(e.coef + 1.96 * e.se), p: normalPValue(e.coef / e.se) };
}

/** The test's odds ratio, or null when the model cannot be fitted (too few files or no spread). */
export function deltaEffect(files, test) {
  const kept = test.keep ? files.filter(test.keep) : files;
  try {
    return fit(kept, test);
  } catch (err) {
    if (err instanceof StudyError) return null;
    throw err;
  }
}

const rate = (files) => (files.length ? `${((100 * files.filter((f) => f.fixed).length) / files.length).toFixed(1)}% of ${files.length}` : "–");
const row = (label, e) => (e ? `| ${label} | ${e.n} | ${e.fixes} | ${e.or.toFixed(2)} (${e.low.toFixed(2)}–${e.high.toFixed(2)}) | ${e.p < 0.001 ? "<0.001" : e.p.toFixed(3)} |` : `| ${label} | – | – | could not be fitted | – |`);

export function deltaMarkdown(files) {
  const drops = files.filter((f) => f.delta <= -STEP);
  const rises = files.filter((f) => f.delta >= STEP);
  const flat = files.filter((f) => Math.abs(f.delta) < STEP);
  return [
    "# Score drops and later fixes (H6): results",
    "",
    `${files.length} files in ${new Set(files.map((f) => f.repo)).size} repositories, each with the first merged pull request that changed it after 2026-06-01, scored before and after that pull request. Outcome: a fix commit on the file in the ${WINDOW_DAYS} days after the merge. Raw fix rates: dropped ≥${STEP} points ${rate(drops)}, within ±${STEP} ${rate(flat)}, rose ≥${STEP} ${rate(rises)}.`,
    "",
    `Odds ratios hold log lines after, log churn of the change, log prior-${WINDOW_DAYS}-day commits and the repository. **Above 1 means drops are followed by more fixes.** The first row was named as the primary test before analysis.`,
    "",
    "| Test | Files | Fixed | Odds ratio (95% CI) | p |",
    "|---|---:|---:|---|---:|",
    ...DELTA_TESTS.map((t) => row(t.label, deltaEffect(files, t))),
    "",
  ].join("\n");
}
