// Step 6: G1's preregistered fallback label (the 40-pair check scored 75%, below 85%): a candidate
// counts as `bug` only when its fix is linked to an issue labelled as a defect. Links are the issue
// and pull request numbers in the fix message, plus the issues those pull requests close. No LLM.
// Writes issue-links.jsonl (resumable cache) and labels-issue.csv (one row per candidate pair).
//   GITHUB_TOKEN=$(gh auth token) node 6-issue-labels.mjs
import { readCsv, writeCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { closingRefs, isBugLabel, issueRefs } from "./evidence.mjs";
import { appendLine, github, readLines } from "./io.mjs";

const CACHE = "issue-links.jsonl";
const MAX_REFS = 5;

/** One issue or pull request: its labels, and for a pull request the issues its body closes. */
async function lookup(get, cache, repo, number) {
  const key = `${repo}#${number}`;
  if (!cache.has(key)) {
    const it = await get(`/repos/${repo}/issues/${number}`);
    const value = { key, found: !!it, pr: !!it?.pull_request, labels: (it?.labels ?? []).map((l) => (typeof l === "string" ? l : l.name)), closes: it?.pull_request ? closingRefs(it.body) : [] };
    appendLine(CACHE, value);
    cache.set(key, value);
  }
  return cache.get(key);
}

/** The defect-labelled issues a fix is linked to, and every linked number it checked. */
async function fixLinks(get, cache, repo, message) {
  const checked = [];
  const bugIssues = [];
  for (const n of issueRefs(message).slice(0, MAX_REFS)) {
    const item = await lookup(get, cache, repo, n);
    checked.push(n);
    if (item.labels.some(isBugLabel)) bugIssues.push(n);
    for (const c of item.closes.slice(0, MAX_REFS)) {
      const closed = await lookup(get, cache, repo, c);
      checked.push(c);
      if (closed.labels.some(isBugLabel)) bugIssues.push(c);
    }
  }
  return { checked: [...new Set(checked)], bugIssues: [...new Set(bugIssues)] };
}

runIfMain(import.meta.url, async () => {
  const get = github(process.env.GITHUB_TOKEN);
  const cache = new Map(readLines(CACHE).map((c) => [c.key, c]));
  const fixes = new Map(readLines("fixes.jsonl").map((f) => [f.key, f]));
  const pairs = new Map();
  // candidates.csv carries multi-line patches that readCsv splits into stray rows; a real row has
  // a full commit sha.
  for (const c of readCsv("candidates.csv")) if (/^[0-9a-f]{40}$/.test(c.fixSha)) pairs.set(`${c.repo}#${c.pr}@${c.fixSha}`, c);
  const rows = [];
  let i = 0;
  for (const c of pairs.values()) {
    const fix = fixes.get(`${c.repo}@${c.fixSha}`);
    const { checked, bugIssues } = await fixLinks(get, cache, c.repo, fix?.message ?? c.fixSubject);
    rows.push({ repo: c.repo, pr: c.pr, fixSha: c.fixSha, verdict: bugIssues.length ? "bug" : "not", linked: checked.join(" "), bugIssues: bugIssues.join(" ") });
    if (++i % 100 === 0) console.log(`${i}/${pairs.size}`);
  }
  writeCsv("labels-issue.csv", rows);
  const bugs = rows.filter((r) => r.verdict === "bug");
  console.log(`labels-issue.csv: ${rows.length} pairs, ${bugs.length} bug, ${new Set(bugs.map((r) => `${r.repo}#${r.pr}`)).size} bug pull requests, ${rows.filter((r) => r.linked).length} with any link`);
});
