// X2 step 18: change events for every graded file, read from local clones. For each repository,
// the first-parent commits after the graded commit up to WINDOW_END, with their numstat, and each
// author's commits in the year before grading. Writes x2-changes.csv. No GitHub API, no grading.
//   node 18-x2-changes.mjs <clones-dir>   # <clones-dir>/<owner>__<name> per repository
// The clones may be blobless: git then fetches the blobs numstat needs from the remote.
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { readCsv, writeCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { runIfMain } from "./main.mjs";
import { AUTHOR_LOOKBACK_START, LOG_FORMAT, WINDOW_END, authorCounts, changeRows, parseLog } from "./x2.mjs";

/** Runs git in one clone; a failure names the repository. */
const gitIn = (repo, dir) => (...args) => {
  try {
    return execFileSync("git", ["-C", dir, ...args], { encoding: "utf8", maxBuffer: 1 << 30 });
  } catch (err) {
    throw new StudyError(repo, `git ${args[0]} failed in ${dir}: ${err.message}`);
  }
};

/** The graded branch's tip, fetched so the window reaches WINDOW_END. */
function branchTip(git, branch) {
  git("fetch", "--quiet", "origin", branch);
  return git("rev-parse", "FETCH_HEAD").trim();
}

function repoRows(commit, git, gradedPaths) {
  const tip = branchTip(git, commit.branch);
  const log = git("log", "--first-parent", "--diff-merges=first-parent", "--no-renames", "--numstat", `--format=${LOG_FORMAT}`, `--until=${WINDOW_END}`, `${commit.sha}..${tip}`);
  const emails = git("log", "--first-parent", "--format=%ae", `--since=${AUTHOR_LOOKBACK_START}`, commit.sha).split("\n").filter(Boolean);
  return changeRows(commit.repo, parseLog(log), gradedPaths, authorCounts(emails));
}

runIfMain(import.meta.url, async () => {
  const clones = process.argv[2];
  if (!clones) throw new StudyError("-", "usage: node 18-x2-changes.mjs <clones-dir>");
  const scores = readCsv("scores.csv");
  const rows = [];
  for (const commit of readCsv("commits.csv")) {
    const graded = new Set(scores.filter((s) => s.repo === commit.repo).map((s) => s.path));
    if (graded.size === 0) continue;
    const found = repoRows(commit, gitIn(commit.repo, join(clones, commit.repo.replace("/", "__"))), graded);
    console.log(`${commit.repo}: ${found.length} change events`);
    rows.push(...found);
  }
  writeCsv("x2-changes.csv", rows);
  console.log(`x2-changes.csv: ${rows.length} change events`);
});
