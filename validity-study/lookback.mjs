// Which graded files had a full 90-day lookback: the file existed at its path on the graded
// branch at the start of the prior window. A file added later has fewer days in which to collect
// prior commits, so its prior churn means something different from an old file's.
import { StudyError } from "./errors.mjs";
import { fileKey, PRIOR_START } from "./study.mjs";

/** The graded branch's file list at PRIOR_START: the tree of the last first-parent commit before
 *  it. First-parent keeps to the branch itself, so a merged side branch's older commits don't count.
 *  `git` runs one git command in the repository's clone and returns its output. */
export function pathsAtStart(git, sha) {
  const start = git("rev-list", "-1", "--first-parent", `--before=${PRIOR_START}`, sha);
  return new Set(git("ls-tree", "-r", "--name-only", start).split("\n"));
}

/** lookback.csv rows for outcome rows, given each repository's file list at PRIOR_START. */
export function lookbackRows(outcomes, pathsAtStart) {
  return outcomes.map((r) => {
    const paths = pathsAtStart.get(r.repo);
    if (!paths) throw new StudyError(r.repo, "no file list at the start of the prior window");
    return { repo: r.repo, path: r.path, fullLookback: paths.has(r.path) ? 1 : 0 };
  });
}

/** The set of files with a full lookback, keyed as fileKey. */
export const fullLookbackKeys = (rows) => new Set(rows.filter((r) => Number(r.fullLookback) === 1).map(fileKey));
