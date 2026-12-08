// Step 14: prior activity for E1's size-and-activity baseline (PREREGISTRATION.md, "E1/E2/E5":
// "a logistic model of size and prior activity"). As in M2b (validity-study/7-prior.mjs): the
// commits on the base branch that touched each changed non-test source file in the 90 days before
// the pull request merged, summed over the pull request's files (at most its 20 largest changed
// files, to bound API calls). Labelled pull requests of the dev and test repositories. Resumable:
// e1-prior.jsonl.
//   GITHUB_TOKEN=$(gh auth token) node 14-e1-prior.mjs
import { runIfMain } from "../validity-study/main.mjs";
import { changedCount, isSource } from "./gpairs.mjs";
import { appendLine, github, pages, readLines } from "./io.mjs";
import { labelled } from "./13-e1-g1.mjs";

const DAYS = 90;
const MAX_FILES = 20;

runIfMain(import.meta.url, async () => {
  const get = github(process.env.GITHUB_TOKEN);
  const pool = new Map(readLines("pool.jsonl").map((p) => [`${p.repo}#${p.number}`, p]));
  const done = new Set(readLines("e1-prior.jsonl").map((r) => r.key));
  const prs = [...labelled("dev"), ...labelled("test")];
  for (const { row } of prs) {
    const key = `${row.repo}#${row.pr}`;
    if (done.has(key)) continue;
    const pr = pool.get(key);
    const until = new Date(Date.parse(pr.mergedAt) - 1000).toISOString();
    const since = new Date(Date.parse(pr.mergedAt) - DAYS * 86400_000).toISOString();
    const files = pr.files
      .filter((f) => isSource(f.filename) && f.status !== "added")
      .sort((a, b) => changedCount(b.patch) - changedCount(a.patch))
      .slice(0, MAX_FILES);
    let commits = 0;
    for (const f of files) {
      const path = `/repos/${row.repo}/commits?sha=${encodeURIComponent(pr.base)}&path=${encodeURIComponent(f.filename)}&since=${since}&until=${until}`;
      commits += (await pages(get, path, 300)).length;
    }
    appendLine("e1-prior.jsonl", { key, files: files.length, priorCommits: commits });
  }
  console.log(`e1-prior.jsonl: ${readLines("e1-prior.jsonl").length} of ${prs.length} pull requests`);
});
