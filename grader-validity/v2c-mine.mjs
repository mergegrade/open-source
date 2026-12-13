// V2c step 2 (V2C-PREREGISTRATION.md): mine the repositories of v2c-repos.csv in order with V2's rules
// (v2-mine.mjs), until the refactor candidates reach 2,000 or 200 repositories have been taken.
// Each clone is bare of a checkout, shallow since 2024-12-15, and deleted after mining. While it is
// there, two things later steps need are taken from it: the refactor candidates' diffs for the
// labeller (data folder only, never committed) and the move detector's answer for every candidate commit.
//   node v2c-mine.mjs <data dir>
//   → v2c-candidates.csv, v2c-mining.csv (one row per repository), v2c-moves.csv; <data>/diffs.jsonl
// Resumable: a repository already in v2c-mining.csv is skipped.
import { execFileSync, spawnSync } from "node:child_process";
import { appendFileSync, existsSync, mkdirSync, readFileSync, rmSync, statfsSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { detectMoves, repoDiff } from "./move-detect.mjs";
import { changeKey } from "./v2-score.mjs";

export const MAX_REFACTORS = 600; // Amendment 2 (was 2,000)
export const MAX_REPOS = 200;
const SHALLOW_SINCE = "2024-12-15";
const CLONE_MINUTES = 30;
const MIN_FREE_GB = 1.5;
process.env.MINE_SINCE = "2025-01-01T00:00:00Z";
process.env.MINE_UNTIL = "2026-12-12T23:59:59Z";
const { mine } = await import("./v2-mine.mjs");

const read = (f) => (existsSync(f) ? parseCsv(readFileSync(f, "utf8")) : []);
const append = (f, rows) => {
  if (!rows.length) return;
  const text = formatCsv(rows);
  appendFileSync(f, existsSync(f) ? text.slice(text.indexOf("\n") + 1) : text);
};
const freeGb = (dir) => {
  const s = statfsSync(dir);
  return (s.bavail * s.bsize) / 1e9;
};

/** Whether mining is over, from the repositories taken and the refactor candidates so far. */
export const finished = (repos, refactors) => refactors >= MAX_REFACTORS || repos >= MAX_REPOS;

/** Shallow clone without a checkout; returns "" or the reason it failed. Stops when the disk runs low. */
function clone(repo, dir) {
  const r = spawnSync("git", ["-c", "core.hooksPath=/dev/null", "clone", "-q", "--no-checkout", "--single-branch", "--no-tags", `--shallow-since=${SHALLOW_SINCE}`, `https://github.com/${repo}.git`, dir], {
    encoding: "utf8",
    timeout: CLONE_MINUTES * 60000,
    env: { ...process.env, GIT_TERMINAL_PROMPT: "0", GIT_LFS_SKIP_SMUDGE: "1" },
  });
  if (r.status === 0) return "";
  if (r.error) return `clone: ${r.error.code ?? "error"}`;
  return `clone: ${(r.stderr.trim().split("\n").pop() ?? "").replace(/[,"]/g, " ").slice(0, 120)}`;
}

function takeRepo(repo, data) {
  const dir = join(data, "clone");
  let error = "";
  for (let attempt = 1; attempt <= 2; attempt++) {
    rmSync(dir, { recursive: true, force: true });
    error = clone(repo, dir);
    if (!error) break;
  }
  if (error) return { error, rows: [], moves: [], diffs: [], freeLeft: freeGb(data) };
  const freeLeft = freeGb(data);
  const rows = mine(dir, repo);
  const moves = [];
  const commits = new Map(rows.map((r) => [r.sha, r]));
  for (const r of commits.values()) {
    const d = detectMoves(repoDiff(dir, r.parent, r.sha));
    for (const m of d.moves.filter((x) => x.toNew)) moves.push({ repo, sha: r.sha, from: m.from, to: m.to, tokens: m.tokens, fromDeleted: m.fromDeleted, toShare: m.toShare });
  }
  const diffs = rows.filter((r) => r.group === "refactor").map((r) => ({
    key: changeKey(r),
    diff: execFileSync("git", ["-C", dir, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "-U2", r.parent, r.sha, "--", r.path], { encoding: "utf8", maxBuffer: 64 << 20 }),
  }));
  return { error: "", rows, moves, diffs, freeLeft };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const data = process.argv[2];
  if (!data) throw new Error("usage: node v2c-mine.mjs <data dir>");
  mkdirSync(data, { recursive: true });
  // DT (DT-PREREGISTRATION.md) mines the same list from a later position into its own files:
  // MINE_OUT=dt MINE_FROM=145. The defaults are V2c's.
  const out = process.env.MINE_OUT ?? "v2c";
  const from = Number(process.env.MINE_FROM ?? 1);
  const repos = read("v2c-repos.csv").filter((r) => Number(r.order) >= from);
  const mined = read(`${out}-mining.csv`);
  const done = new Set(mined.map((r) => r.repo));
  let refactors = mined.reduce((s, r) => s + Number(r.refactors), 0);
  for (const r of repos) {
    if (finished(done.size, refactors)) break;
    if (done.has(r.repo)) continue;
    if (freeGb(data) < MIN_FREE_GB) throw new Error(`less than ${MIN_FREE_GB} GB free: stopped before ${r.repo}`);
    const t = Date.now();
    const got = takeRepo(r.repo, data);
    rmSync(join(data, "clone"), { recursive: true, force: true });
    if (got.error && got.freeLeft < MIN_FREE_GB) throw new Error(`disk low while cloning ${r.repo}: ${got.error}`);
    // Rows first, the log row last: a crash in between is seen as a repository without a log row.
    append(`${out}-candidates.csv`, got.rows);
    append(`${out}-moves.csv`, got.moves);
    for (const d of got.diffs) appendFileSync(join(data, "diffs.jsonl"), `${JSON.stringify(d)}\n`);
    const n = got.rows.filter((x) => x.group === "refactor").length;
    append(`${out}-mining.csv`, [{ order: r.order, repo: r.repo, status: got.error || "ok", refactors: n, controls: got.rows.length - n, seconds: Math.round((Date.now() - t) / 1000) }]);
    done.add(r.repo);
    refactors += n;
    console.log(`${new Date().toISOString()} ${done.size} ${r.repo} ${got.error || "ok"} refactors +${n} = ${refactors}, controls ${got.rows.length - n}, free ${got.freeLeft.toFixed(1)} GB`);
  }
  writeFileSync(join(data, "mining-done"), `${done.size} repositories, ${refactors} refactor candidates\n`);
  console.log(`done: ${done.size} repositories, ${refactors} refactor candidates`);
}
