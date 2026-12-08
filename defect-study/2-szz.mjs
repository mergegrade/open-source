// Step 2: SZZ candidates. For every source file a pool pull request added lines to, the defect
// fixes on that file after the merge (up to now), and the pull request's lines each one removed.
// Writes candidates.csv (one row per pull request, file and fix) and prs.csv (one row per pull
// request, with E3's counts). Fix commits are cached in fixes.jsonl, progress in szz.jsonl.
//   GITHUB_TOKEN=$(gh auth token) node 2-szz.mjs
import { writeCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { appendLine, github, pages, readLines } from "./io.mjs";
import { followedFiles, inducedLines, isDefectFix } from "./szz.mjs";
import { untestedChange } from "./untested.mjs";

const PATCH_CHARS = 3000;
/** A busy file can have hundreds of later commits; the fixes among the first 300 are enough. */
const MAX_COMMITS = 300;

/** A fix commit, cached by sha: message, date and each file's patch (shortened). */
async function fixCommit(get, cache, repo, sha) {
  const key = `${repo}@${sha}`;
  if (!cache.has(key)) {
    const c = await get(`/repos/${repo}/commits/${sha}`);
    const value = { key, message: c?.commit.message ?? "", date: c?.commit.committer.date ?? "", files: (c?.files ?? []).map((f) => ({ filename: f.filename, patch: (f.patch ?? "").slice(0, 20000) })) };
    appendLine("fixes.jsonl", value);
    cache.set(key, value);
  }
  return cache.get(key);
}

/** The candidates for one file of one pull request. */
async function fileCandidates(get, cache, pr, file) {
  const since = new Date(Date.parse(pr.mergedAt) + 1000).toISOString();
  const later = await pages(get, `/repos/${pr.repo}/commits?sha=${encodeURIComponent(pr.base)}&path=${encodeURIComponent(file.filename)}&since=${since}`, MAX_COMMITS);
  const rows = [];
  for (const c of later.filter((c) => c.sha !== pr.mergeSha && isDefectFix(c.commit.message))) {
    const fix = await fixCommit(get, cache, pr.repo, c.sha);
    const fixPatch = fix.files.find((f) => f.filename === file.filename)?.patch ?? "";
    const lines = inducedLines(file.patch, fixPatch);
    if (lines.length === 0) continue;
    rows.push({ repo: pr.repo, pr: pr.number, file: file.filename, fixSha: c.sha, fixDate: fix.date, fixSubject: fix.message.split("\n")[0], lines: lines.length, example: lines[0], fixPatch: fixPatch.slice(0, PATCH_CHARS) });
  }
  return rows;
}

/** prs.csv's row for one pull request. */
const prRow = (pr, candidates) => ({
  repo: pr.repo,
  pr: pr.number,
  mergedAt: pr.mergedAt,
  changed: pr.changed,
  files: pr.changedFiles,
  insider: pr.insider,
  ...untestedChange(pr.files),
  candidates: candidates.length,
});

runIfMain(import.meta.url, async () => {
  const get = github(process.env.GITHUB_TOKEN);
  const cache = new Map(readLines("fixes.jsonl").map((f) => [f.key, f]));
  const done = new Map(readLines("szz.jsonl").map((d) => [`${d.repo}#${d.number}`, d]));
  const pool = readLines("pool.jsonl");
  for (const [i, pr] of pool.entries()) {
    if (done.has(`${pr.repo}#${pr.number}`)) continue;
    const candidates = [];
    for (const file of followedFiles(pr.files)) candidates.push(...(await fileCandidates(get, cache, pr, file)));
    const result = { repo: pr.repo, number: pr.number, row: prRow(pr, candidates), candidates };
    appendLine("szz.jsonl", result);
    done.set(`${pr.repo}#${pr.number}`, result);
    if (i % 25 === 0) console.log(`${i}/${pool.length}`);
  }
  const results = [...done.values()];
  writeCsv("prs.csv", results.map((r) => r.row));
  writeCsv("candidates.csv", results.flatMap((r) => r.candidates));
  console.log(`prs.csv: ${results.length}; candidates.csv: ${results.reduce((n, r) => n + r.candidates.length, 0)}`);
});
