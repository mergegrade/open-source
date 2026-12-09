// V4 step 1 (V4-PREREGISTRATION.md): merged PRs of the 28 repositories with at least one human
// inline review comment and at least two scored source files. No scoring or classification here.
// Resumable: a repository already in v4-prs.csv is skipped.
//   GITHUB_TOKEN=$(gh auth token) node v4-mine.mjs   → v4-prs.csv, v4-files.csv, v4-comments.jsonl
import { appendFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { isScored } from "./v2-mine.mjs";

export const SINCE = "2025-06-01T00:00:00Z";
export const UNTIL = "2026-12-01T00:00:00Z";
export const PER_REPO = 25; // Amendment 1 (was 40)
const MAX_FILES = 30;
const MAX_LIST_PAGES = 30;

export const isBot = (user) => !user || user.type === "Bot" || /\[bot\]$|-bot$|^(dependabot|renovate|github-actions|codecov|vercel|netlify|changeset-bot|coderabbitai|copilot)/i.test(user.login ?? "");

/** Human inline review comments not written by the PR author. */
export function humanComments(comments, author) {
  return comments.filter((c) => !isBot(c.user) && c.user.login !== author);
}

/** Eligible scored files of a PR (modified or added, not renamed or removed), or null if the PR is out. */
export function eligibleFiles(files) {
  if (files.length > MAX_FILES || files.length >= 100) return null;
  const scored = files.filter((f) => isScored(f.filename) && (f.status === "modified" || f.status === "added"));
  return scored.length >= 2 ? scored : null;
}

/** The commit reviewers first commented on: original_commit_id of the earliest human comment. */
export function referenceCommit(comments) {
  const first = [...comments].sort((a, b) => a.created_at.localeCompare(b.created_at))[0];
  return first?.original_commit_id ?? null;
}

async function get(token, path) {
  for (let attempt = 1; ; attempt++) {
    const res = await fetch(`https://api.github.com${path}`, { headers: { authorization: `Bearer ${token}`, accept: "application/vnd.github+json", "user-agent": "grader-validity" } });
    if (res.status === 200) return res.json();
    if ((res.status === 403 || res.status === 429) && attempt <= 6) {
      const reset = Number(res.headers.get("x-ratelimit-reset")) * 1000;
      const wait = Math.max(60_000, Math.min(3_600_000, reset - Date.now() + 5_000)) || 60_000;
      console.log(`rate limited, waiting ${Math.round(wait / 1000)}s`);
      await new Promise((r) => setTimeout(r, wait));
      continue;
    }
    if (res.status >= 500 && attempt <= 3) { await new Promise((r) => setTimeout(r, 5000 * attempt)); continue; }
    throw new Error(`${res.status} for ${path}`);
  }
}

async function pages(token, path) {
  const out = [];
  for (let page = 1; page <= 10; page++) {
    const batch = await get(token, `${path}${path.includes("?") ? "&" : "?"}per_page=100&page=${page}`);
    out.push(...batch);
    if (batch.length < 100) break;
  }
  return out;
}

const csvCell = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
const csvLine = (vals) => vals.map(csvCell).join(",") + "\n";

/** Rows of one repository are written together at its end, so an interrupted repository is redone whole. */
async function mineRepo(token, repo) {
  let kept = 0;
  const out = { prs: "", files: "", comments: "" };
  for (let page = 1; page <= MAX_LIST_PAGES && kept < PER_REPO; page++) {
    const prs = await get(token, `/repos/${repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100&page=${page}`);
    if (!prs.length) break;
    for (const pr of prs) {
      if (kept >= PER_REPO) break;
      if (!pr.merged_at || pr.merged_at < SINCE || pr.merged_at >= UNTIL || isBot(pr.user)) continue;
      const human = humanComments(await pages(token, `/repos/${repo}/pulls/${pr.number}/comments`), pr.user.login);
      if (!human.length) continue;
      const files = eligibleFiles(await pages(token, `/repos/${repo}/pulls/${pr.number}/files`));
      if (!files) continue;
      const ref = referenceCommit(human);
      kept++;
      out.prs += csvLine([repo, pr.number, pr.merged_at, ref, files.length, human.length]);
      for (const f of files) out.files += csvLine([repo, pr.number, f.filename, f.status, f.additions, f.deletions]);
      for (const c of human) {
        out.comments += JSON.stringify({ id: c.id, repo, pr: pr.number, path: c.path, reply: c.in_reply_to_id ? 1 : 0, commit: c.original_commit_id, created: c.created_at, body: c.body, hunk: String(c.diff_hunk ?? "").split("\n").slice(-20).join("\n") }) + "\n";
      }
    }
    if (prs.at(-1).updated_at < SINCE) break;
  }
  appendFileSync("v4-comments.jsonl", out.comments);
  appendFileSync("v4-files.csv", out.files);
  appendFileSync("v4-prs.csv", out.prs);
  return kept;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const token = process.env.GITHUB_TOKEN;
  if (!token) throw new Error("set GITHUB_TOKEN");
  if (!existsSync("v4-prs.csv")) writeFileSync("v4-prs.csv", "repo,pr,mergedAt,ref,scoredFiles,humanComments\n");
  if (!existsSync("v4-files.csv")) writeFileSync("v4-files.csv", "repo,pr,path,status,additions,deletions\n");
  const done = new Set(readFileSync("v4-prs.csv", "utf8").trim().split("\n").slice(1).map((l) => l.split(",")[0]));
  const repos = readFileSync("v4-repos.txt", "utf8").split("\n").map((s) => s.trim()).filter(Boolean);
  for (const repo of repos) {
    if (done.has(repo)) continue;
    const n = await mineRepo(token, repo);
    console.log(`${new Date().toISOString()} ${repo}: ${n} PRs`);
  }
  console.log("done");
}
