// H6 step 14: for each graded file, the first merged pull request (from prs.csv, bots excluded)
// that changed it in place; the file scored just before and just after that pull request with the
// production engine (POST /internal/score-file, cached by blob); and its fix and all commits in the
// 90 days after and before the merge. Writes deltas.csv; sources are not kept.
// Resumable: finished pull requests and files are appended to .h6-progress.jsonl and skipped on
// the next run, so a rate limit or a dropped connection costs only the file in hand.
//   GITHUB_TOKEN=... INTERNAL_TOKEN=... node 14-deltas.mjs [https://app.mergegrade.dev]
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { readCsv, writeCsv } from "./csv.mjs";
import { changedFiles, firstChanges, fixCount, windowAround } from "./delta.mjs";
import { StudyError } from "./errors.mjs";
import { allPages, githubClient } from "./github.mjs";
import { runIfMain } from "./main.mjs";
import { fileKey } from "./study.mjs";

const PROGRESS = ".h6-progress.jsonl";

/** A scorer bound to the app's internal endpoint; returns the score, or "" when unscored. */
export function scoreClient(base, token, fetcher = fetch) {
  if (!token) throw new StudyError("MergeGrade", "set INTERNAL_TOKEN");
  return async (path, source) => {
    const res = await fetcher(`${base}/internal/score-file`, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: JSON.stringify({ path, source }),
    });
    if (res.status === 413) return UNSCORED;
    if (res.status !== 200) throw new StudyError("MergeGrade", `${res.status} scoring ${path}`);
    const out = await res.json();
    return out.result?.status === "scored" ? { score: out.result.score, lines: out.result.lines } : { score: "", lines: out.result?.lines ?? "" };
  };
}

/** The blob's text, or null when GitHub leaves it out (files over 1 MB come back with encoding "none"). */
const decode = (blob) => (blob.encoding === "none" || typeof blob.content !== "string" ? null : Buffer.from(blob.content, blob.encoding === "base64" ? "base64" : "utf8").toString("utf8"));
const UNSCORED = { score: "", lines: "" };

/** A file's text, or null when GitHub will not serve it (404); the row
 *  then stays in deltas.csv unscored on that side, so one file never stops the run. */
async function sourceOf(get, path) {
  try {
    return decode(await get(path));
  } catch (err) {
    if (err instanceof StudyError && / 404 /.test(err.message)) return null;
    throw err;
  }
}

/** Merge time, parent commit and in-place changed graded files of one pull request. */
export async function pullRequestChanges(get, pr) {
  const meta = await get(`/repos/${pr.repo}/pulls/${pr.number}`);
  if (!meta.merged_at || !meta.merge_commit_sha) return [];
  const merge = await get(`/repos/${pr.repo}/commits/${meta.merge_commit_sha}`);
  const parent = merge.parents?.[0]?.sha;
  if (!parent) return [];
  const files = await allPages(get, `/repos/${pr.repo}/pulls/${pr.number}/files`);
  return changedFiles(files, new Set(pr.touched.split(" "))).map((f) => ({
    repo: pr.repo, number: pr.number, path: f.filename, mergedAt: meta.merged_at, branch: meta.base.ref,
    parent, afterBlob: f.sha, additions: f.additions, deletions: f.deletions,
  }));
}

const messages = async (get, c, side) => {
  const w = windowAround(c.mergedAt, side);
  const q = `sha=${encodeURIComponent(c.branch)}&path=${encodeURIComponent(c.path)}&since=${w.since}&until=${w.until}`;
  return (await allPages(get, `/repos/${c.repo}/commits?${q}`)).map((x) => x.commit.message);
};

/** One deltas.csv row: scores on both sides, the change's size, and the commits around it. */
export async function deltaRow(get, score, c) {
  const beforeSource = await sourceOf(get, `/repos/${c.repo}/contents/${c.path.split("/").map(encodeURIComponent).join("/")}?ref=${c.parent}`);
  const afterSource = await sourceOf(get, `/repos/${c.repo}/git/blobs/${c.afterBlob}`);
  const b = beforeSource === null ? UNSCORED : await score(c.path, beforeSource);
  const a = afterSource === null ? UNSCORED : await score(c.path, afterSource);
  const later = await messages(get, c, "after");
  const prior = await messages(get, c, "before");
  return {
    repo: c.repo, path: c.path, number: c.number, mergedAt: c.mergedAt, before: b.score, after: a.score, linesAfter: a.lines,
    additions: c.additions, deletions: c.deletions, commits: later.length, fixes: fixCount(later), priorCommits: prior.length,
  };
}

function loadProgress() {
  const done = { prs: new Map(), rows: new Map() };
  if (!existsSync(PROGRESS)) return done;
  for (const line of readFileSync(PROGRESS, "utf8").split("\n").filter(Boolean)) {
    const entry = JSON.parse(line);
    if (entry.pr) done.prs.set(entry.pr, entry.changes);
    else done.rows.set(fileKey(entry.row), entry.row);
  }
  return done;
}

/** `branches`: each repo's study branch (commits.csv). Pull requests merged into any other branch
 *  are left out: H6 follows the graded file on that branch, and other branches may be gone. */
export async function collectDeltas(get, score, prs, branches, save = () => {}, done = { prs: new Map(), rows: new Map() }) {
  const candidates = [];
  for (const pr of prs.filter((p) => p.bot !== "1")) {
    const id = `${pr.repo}#${pr.number}`;
    if (!done.prs.has(id)) {
      const changes = await pullRequestChanges(get, pr);
      done.prs.set(id, changes);
      save({ pr: id, changes });
    }
    candidates.push(...done.prs.get(id).filter((c) => c.branch === branches.get(c.repo)));
  }
  const rows = [];
  for (const c of firstChanges(candidates)) {
    if (!done.rows.has(fileKey(c))) {
      const row = await deltaRow(get, score, c);
      done.rows.set(fileKey(c), row);
      save({ row });
    }
    rows.push(done.rows.get(fileKey(c)));
  }
  return rows;
}

runIfMain(import.meta.url, async () => {
  const get = githubClient(process.env.GITHUB_TOKEN);
  const score = scoreClient(process.argv[2] ?? "https://app.mergegrade.dev", process.env.INTERNAL_TOKEN);
  const save = (entry) => appendFileSync(PROGRESS, `${JSON.stringify(entry)}\n`);
  const branches = new Map(readCsv("commits.csv").map((c) => [c.repo, c.branch]));
  const rows = await collectDeltas(get, score, readCsv("prs.csv"), branches, save, loadProgress());
  writeCsv("deltas.csv", rows);
  const both = rows.filter((r) => r.before !== "" && r.after !== "");
  console.log(`deltas.csv: ${rows.length} files, ${both.length} scored on both sides`);
});
