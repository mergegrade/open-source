// Step 5: evidence for re-judging the G1 `bug` labels (2026-12-07). For every labels.csv pair
// judged `bug`, it gathers what the fix patch alone could not show: the pull request's own hunks
// with the matched lines, which of them the pull request only moved, the commits that touched the
// file between the merge and the fix, the fix's full message and the issues it names, and the
// other pull requests the same fix was traced to. Writes evidence.jsonl (resumable).
//   GITHUB_TOKEN=$(gh auth token) node 5-evidence.mjs
import { readCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { hunksWith, issueRefs, preexisting } from "./evidence.mjs";
import { appendLine, github, pages, readLines } from "./io.mjs";
import { inducedLines } from "./szz.mjs";

const OUT = "evidence.jsonl";
const MAX_BETWEEN = 30;
const MAX_ISSUES = 3;
const cut = (text, n) => String(text ?? "").slice(0, n);

/** The issue or pull request a fix names, as far as a judge needs it. */
async function issue(get, repo, number) {
  const it = await get(`/repos/${repo}/issues/${number}`);
  if (!it) return { number, missing: true };
  return { number, kind: it.pull_request ? "pr" : "issue", title: it.title, createdAt: it.created_at, body: cut(it.body, 600) };
}

/** Commits on the file after the merge and before the fix (newest first), as sha, date, subject. */
async function between(get, repo, file, pr, fixDate) {
  const since = new Date(Date.parse(pr.mergedAt) + 1000).toISOString();
  const until = new Date(Date.parse(fixDate) - 1000).toISOString();
  const path = `/repos/${repo}/commits?sha=${encodeURIComponent(pr.base)}&path=${encodeURIComponent(file)}&since=${since}&until=${until}`;
  const list = await pages(get, path, MAX_BETWEEN);
  return list.map((c) => ({ sha: c.sha.slice(0, 10), date: c.commit.committer.date, subject: c.commit.message.split("\n")[0] }));
}

/** One file's part of the evidence: the pull request's side, the fix's side, what came between. */
async function fileEvidence(get, pr, fix, file) {
  const prPatch = pr.files.find((f) => f.filename === file)?.patch ?? "";
  const fixPatch = fix.files.find((f) => f.filename === file)?.patch ?? "";
  const lines = inducedLines(prPatch, fixPatch);
  return {
    file,
    matched: lines,
    movedByPr: preexisting(prPatch, lines),
    prHunks: hunksWith(prPatch, lines),
    fixPatch: cut(fixPatch, 4000),
    between: await between(get, pr.repo, file, pr, fix.date),
  };
}

/** The whole evidence record for one labelled pair. */
async function pairEvidence(get, label, pr, fix, candidates) {
  const files = candidates.filter((c) => c.fixSha === label.fixSha && Number(c.pr) === pr.number && c.repo === pr.repo);
  const otherPrs = [...new Set(candidates.filter((c) => c.fixSha === label.fixSha && c.repo === pr.repo && Number(c.pr) !== pr.number).map((c) => Number(c.pr)))];
  const refs = issueRefs(fix.message).slice(0, MAX_ISSUES);
  return {
    repo: pr.repo,
    pr: pr.number,
    fixSha: label.fixSha,
    claude: label.verdict,
    pull: { title: pr.title, body: cut(pr.body, 1200), mergedAt: pr.mergedAt },
    fix: { date: fix.date, message: cut(fix.message, 2000), issues: await Promise.all(refs.map((n) => issue(get, pr.repo, n))) },
    otherPrs,
    files: await Promise.all([...new Set(files.map((c) => c.file))].map((f) => fileEvidence(get, pr, fix, f))),
  };
}

runIfMain(import.meta.url, async () => {
  const get = github(process.env.GITHUB_TOKEN);
  const pool = new Map(readLines("pool.jsonl").map((p) => [`${p.repo}#${p.number}`, p]));
  const fixes = new Map(readLines("fixes.jsonl").map((f) => [f.key, f]));
  const candidates = readCsv("candidates.csv");
  const done = new Set(readLines(OUT).map((e) => `${e.repo}#${e.pr}@${e.fixSha}`));
  const bugs = readCsv("labels.csv").filter((l) => l.verdict === "bug");
  for (const [i, label] of bugs.entries()) {
    if (done.has(`${label.repo}#${label.pr}@${label.fixSha}`)) continue;
    const pr = pool.get(`${label.repo}#${label.pr}`);
    const fix = fixes.get(`${label.repo}@${label.fixSha}`);
    if (!pr || !fix) {
      console.log(`skip ${label.repo}#${label.pr} ${label.fixSha.slice(0, 10)}: ${pr ? "fix" : "pull request"} not cached`);
      continue;
    }
    appendLine(OUT, await pairEvidence(get, label, pr, fix, candidates));
    if (i % 25 === 0) console.log(`${i}/${bugs.length}`);
  }
  console.log(`${OUT}: ${readLines(OUT).length} of ${bugs.length} bug pairs`);
});
