// Step 17: for each graded file, did it exist at its path when the prior window opened
// (PRIOR_START)? Needs a clone of each repository (blobless and shallow since 2026-02-01 is enough:
// only commits and trees are read). Writes lookback.csv (repo, path, fullLookback).
//   node 17-lookback.mjs <clones-dir>   # <clones-dir>/<owner>__<name> per repository
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { readCsv, writeCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { lookbackRows, pathsAtStart } from "./lookback.mjs";
import { runIfMain } from "./main.mjs";

/** Runs git in one clone; a failure (missing clone, commit outside a shallow clone) names the repo. */
const gitIn = (repo, dir) => (...args) => {
  try {
    return execFileSync("git", ["-C", dir, ...args], { encoding: "utf8", maxBuffer: 1 << 30 }).trim();
  } catch (err) {
    throw new StudyError(repo, `git ${args[0]} failed in ${dir}: ${err.message}`);
  }
};

runIfMain(import.meta.url, async () => {
  const clones = process.argv[2];
  if (!clones) throw new StudyError("-", "usage: node 17-lookback.mjs <clones-dir>");
  const paths = new Map(readCsv("commits.csv").map((c) => [c.repo, pathsAtStart(gitIn(c.repo, join(clones, c.repo.replace("/", "__"))), c.sha)]));
  const rows = lookbackRows(readCsv("outcomes.csv"), paths);
  writeCsv("lookback.csv", rows);
  console.log(`lookback.csv: ${rows.length} files, ${rows.filter((r) => !r.fullLookback).length} added during the prior window`);
});
