// Step 17: for each graded file, did it exist at its path when the prior window opened
// (PRIOR_START)? Needs a clone of each repository (blobless and shallow since 2026-02-01 is enough:
// only commits and trees are read). Writes lookback.csv (repo, path, fullLookback).
//   node 17-lookback.mjs <clones-dir>   # <clones-dir>/<owner>__<name> per repository
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { readCsv, writeCsv } from "./csv.mjs";
import { lookbackRows } from "./lookback.mjs";
import { runIfMain } from "./main.mjs";
import { PRIOR_START } from "./study.mjs";

const git = (dir, ...args) => execFileSync("git", ["-C", dir, ...args], { encoding: "utf8", maxBuffer: 1 << 30 }).trim();

/** The graded branch's file list at PRIOR_START: the last first-parent commit before it. */
function pathsAtStart(dir, sha) {
  const start = git(dir, "rev-list", "-1", "--first-parent", `--before=${PRIOR_START}`, sha);
  return new Set(git(dir, "ls-tree", "-r", "--name-only", start).split("\n"));
}

runIfMain(import.meta.url, async () => {
  const clones = process.argv[2];
  const paths = new Map(readCsv("commits.csv").map((c) => [c.repo, pathsAtStart(join(clones, c.repo.replace("/", "__")), c.sha)]));
  const rows = lookbackRows(readCsv("outcomes.csv"), paths);
  writeCsv("lookback.csv", rows);
  console.log(`lookback.csv: ${rows.length} files, ${rows.filter((r) => !r.fullLookback).length} added after ${PRIOR_START}`);
});
