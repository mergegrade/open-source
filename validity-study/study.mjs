// What the study measures, as data and pure functions: the dates, the repositories, the fix
// rule, and how a file's commits become its outcome. The numbered scripts only do the I/O.
import { readFileSync } from "node:fs";

/** Files are graded as they were on this day; outcomes are counted for the 90 days after it. */
export const AS_OF = "2026-06-01T00:00:00Z";
export const OUTCOME_DAYS = 90;
export const OUTCOME_END = new Date(Date.parse(AS_OF) + OUTCOME_DAYS * 86_400_000).toISOString();

/** A commit counts as a defect fix when its message says fix, bug, revert or hotfix as a word.
 *  Kept simple and published, so anyone can re-run it or swap in a stricter rule. */
export const FIX_MESSAGE = /\b(fix(e[sd])?|bug(s|fix)?|revert(s|ed)?|hotfix)\b/i;

/** owner/name lines of a repository list, without comments and blank lines. */
export const parseRepoList = (text) =>
  text
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line && !line.startsWith("#"));

export const readRepos = () => parseRepoList(readFileSync(new URL("./repos.txt", import.meta.url), "utf8"));

/** A graded file's outcome from the messages of the commits that touched it in the window. */
export function outcomeOf(file, messages) {
  const fixes = messages.filter((m) => FIX_MESSAGE.test(m)).length;
  return { ...file, commits: messages.length, fixes, fixed: fixes > 0 ? 1 : 0 };
}

/** The commits-list query for one file in the outcome window. */
export const windowQuery = (branch, path) => `sha=${encodeURIComponent(branch)}&path=${encodeURIComponent(path)}&since=${AS_OF}&until=${OUTCOME_END}`;

/** The rows of a `wrangler d1 execute --json` result that carry a score. MergeGrade stores the
 *  name GitHub gives today (facebook/react became react/react), so each row takes its repository
 *  name from the commits.csv row with the same sha when there is one: step 4 looks names up there. */
export function scoredRows(exported, commits = []) {
  const results = Array.isArray(exported) ? exported[0]?.results : undefined;
  if (!Array.isArray(results)) return [];
  const nameOf = new Map(commits.map((c) => [c.sha, c.repo]));
  return results
    .filter((r) => r.score !== null)
    .map(({ repo, sha, path, score, lines }) => ({ repo: nameOf.get(sha) ?? repo, sha, path, score, lines }));
}

/** Activity before grading, for M2b's control: the commits that touched a file in the 90 days up
 *  to AS_OF. Unlike commits in the outcome window, they cannot share a cause with the outcome. */
export const PRIOR_START = new Date(Date.parse(AS_OF) - OUTCOME_DAYS * 86_400_000).toISOString();
export const priorQuery = (branch, path) => `sha=${encodeURIComponent(branch)}&path=${encodeURIComponent(path)}&since=${PRIOR_START}&until=${AS_OF}`;

/** A key that joins rows of different steps' CSVs on the same file. */
export const fileKey = (row) => `${row.repo}\u0000${row.path}`;
