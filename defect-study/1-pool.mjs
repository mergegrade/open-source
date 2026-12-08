// Step 1: the pull requests of the study and their diffs. The pool is M2c's merged, non-bot pull
// requests (../validity-study/prs.csv: 25 repositories, merged in the 90 days after 2026-06-01, so
// each has had at least 90 days for a fix). Appends to pool.jsonl and resumes on a rerun.
//   GITHUB_TOKEN=$(gh auth token) node 1-pool.mjs
import { readCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { appendLine, github, pages, readLines } from "./io.mjs";

const POOL = "pool.jsonl";
/** GitHub lists at most 3,000 files; beyond 100 the study has no use for the pull request. */
const MAX_FILES = 100;

/** One pool entry: the pull request's facts and each file's patch. */
export async function poolEntry(get, repo, number) {
  const pr = await get(`/repos/${repo}/pulls/${number}`);
  if (!pr?.merged_at) return null;
  const files = await pages(get, `/repos/${repo}/pulls/${number}/files`, MAX_FILES);
  return {
    repo,
    number: Number(number),
    title: pr.title,
    body: (pr.body ?? "").slice(0, 4000),
    mergedAt: pr.merged_at,
    base: pr.base.ref,
    mergeSha: pr.merge_commit_sha,
    changed: pr.additions + pr.deletions,
    changedFiles: pr.changed_files,
    insider: ["OWNER", "MEMBER", "COLLABORATOR"].includes(pr.author_association) ? 1 : 0,
    files: files.map((f) => ({ filename: f.filename, status: f.status, patch: f.patch ?? "" })),
  };
}

runIfMain(import.meta.url, async () => {
  const get = github(process.env.GITHUB_TOKEN);
  const done = new Set(readLines(POOL).map((p) => `${p.repo}#${p.number}`));
  const todo = readCsv("../validity-study/prs.csv").filter((r) => r.bot === "0" && !done.has(`${r.repo}#${r.number}`));
  console.log(`${done.size} done, ${todo.length} to fetch`);
  for (const [i, r] of todo.entries()) {
    const entry = await poolEntry(get, r.repo, r.number);
    if (entry) appendLine(POOL, entry);
    if (i % 50 === 0) console.log(`${i}/${todo.length}`);
  }
  console.log(`pool.jsonl: ${readLines(POOL).length} pull requests`);
});
