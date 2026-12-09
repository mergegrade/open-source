// X1c step 1: mine candidate before/after pairs from real commits (X1C-PREREGISTRATION.md,
// rules 1-5). No scoring here: the full candidate list is written before any version is scored.
//
//   node x1c-mine.mjs <clone dir> <owner/name> >> x1c-candidates.csv
//
// The clone needs full blobs for 2023-06-01 onward on the default branch, e.g.
//   git clone --single-branch --no-tags --shallow-since=2023-05-15 https://github.com/<repo> <dir>
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { exportedNames, shape } from "./x1.mjs";

export const SINCE = "2023-06-01";
export const UNTIL = "2026-11-29";
const MIN_LINES = 120;
const MAX_LINES = 450;
// X1d widens rule 3 to 30% (X1D-PREREGISTRATION.md) through X1C_SIZE_TOLERANCE.
const SIZE_TOLERANCE = Number(process.env.X1C_SIZE_TOLERANCE ?? 0.1);
const MIN_CHURN = 0.25;

const SOURCE = /\.(ts|tsx|js|mjs|cjs)$/;
// Tests, stories, fixtures, declarations, generated, vendored and example code are not sources.
const NOT_SOURCE = /(^|\/)(test|tests|__tests__|__mocks__|fixtures?|examples?|e2e|bench|benchmarks?|vendor|dist|build|generated|scripts)\/|\.(test|spec|stories|story|bench)\.[cm]?[jt]sx?$|\.d\.ts$|(^|\/)(compiled|node_modules)\//;
const TEST = /(^|\/)(test|tests|__tests__)\/|\.(test|spec)\.[cm]?[jt]sx?$/;

export const isSource = (path) => SOURCE.test(path) && !NOT_SOURCE.test(path);
export const isTest = (path) => TEST.test(path);

/** Commits of `git log --first-parent --format=@%H %P --numstat`, as {sha, parent, files}. */
export function parseLog(text) {
  const commits = [];
  for (const block of text.split("\n@").map((b) => b.replace(/^@/, ""))) {
    const [head, ...rest] = block.split("\n");
    if (!head.trim()) continue;
    const [sha, parent] = head.trim().split(" ");
    const files = rest
      .filter((l) => l.includes("\t"))
      .map((l) => {
        const [a, d, path] = l.split("\t");
        return { path, added: a === "-" ? NaN : Number(a), deleted: d === "-" ? NaN : Number(d) };
      });
    commits.push({ sha, parent, files });
  }
  return commits;
}

/** The one changed source file of a commit (rule 2), or null when there is none or several. */
export function singleSource(commit) {
  const sources = commit.files.filter((f) => isSource(f.path));
  if (sources.length !== 1 || !commit.parent) return null;
  const f = sources[0];
  return Number.isFinite(f.added) && !f.path.includes("=>") ? f : null;
}

/** Why a before/after pair fails rules 3-5, or [] when it passes. */
export function candidateProblems(before, after, change) {
  const b = shape(before);
  const a = shape(after);
  const problems = [];
  if (b.lines < MIN_LINES || b.lines > MAX_LINES || a.lines < MIN_LINES || a.lines > MAX_LINES) problems.push("size");
  if (Math.abs(a.lines - b.lines) > SIZE_TOLERANCE * b.lines) problems.push("size change");
  if (change.added + change.deleted < MIN_CHURN * b.lines) problems.push("churn");
  const names = exportedNames(before).join();
  if (!names || names !== exportedNames(after).join()) problems.push("exports");
  return problems;
}

const git = (dir, ...args) => {
  const r = spawnSync("git", ["-C", dir, ...args], { encoding: "utf8", maxBuffer: 1 << 30 });
  if (r.status !== 0) throw new Error(`git ${args[0]} failed: ${r.stderr.slice(0, 200)}`);
  return r.stdout;
};

function mine(dir, repo) {
  const log = git(dir, "log", "--first-parent", `--since=${SINCE}`, `--until=${UNTIL}`, "--format=@%H %P", "--numstat", "--no-renames");
  const rows = [];
  for (const c of parseLog(log)) {
    const f = singleSource(c);
    if (!f || f.added + f.deleted < 30) continue;
    let before, after;
    try {
      before = git(dir, "show", `${c.parent.split(" ")[0]}:${f.path}`);
      after = git(dir, "show", `${c.sha}:${f.path}`);
    } catch {
      continue;
    }
    if (candidateProblems(before, after, f).length) continue;
    const b = shape(before);
    const a = shape(after);
    const tests = c.files.filter((x) => isTest(x.path)).length;
    rows.push([repo, c.sha, c.parent.split(" ")[0], f.path, b.lines, a.lines, b.comments, a.comments, f.added, f.deleted, tests].join(","));
  }
  return rows;
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [dir, repo] = process.argv.slice(2);
  if (!dir || !repo) {
    console.error("usage: node x1c-mine.mjs <clone dir> <owner/name>");
    process.exit(2);
  }
  const rows = mine(dir, repo);
  if (rows.length) console.log(rows.join("\n"));
  console.error(`${repo}: ${rows.length} candidates`);
}
