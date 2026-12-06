// M2c step 10: the merged pull requests behind the commits that touched graded files in the 90
// days after grading, with their cost signals. Writes prs.csv. Direct pushes have no pull request
// and are left out.
//   GITHUB_TOKEN=... node 10-prs.mjs
import { prRow } from "./cost.mjs";
import { readCsv, writeCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { allPages, githubClient } from "./github.mjs";
import { runIfMain } from "./main.mjs";
import { windowQuery } from "./study.mjs";

/** The graded paths each pull request touched, keyed by repo#number, from the files' commits. */
async function touchedByPullRequest(get, scores, commits) {
  const branches = new Map(commits.map((c) => [c.repo, c.branch]));
  const pullsOf = new Map();
  const touched = new Map();
  for (const file of scores) {
    const branch = branches.get(file.repo);
    if (!branch) throw new StudyError(file.repo, "missing from commits.csv; run step 1 again");
    for (const commit of await allPages(get, `/repos/${file.repo}/commits?${windowQuery(branch, file.path)}`)) {
      const key = `${file.repo}@${commit.sha}`;
      if (!pullsOf.has(key)) pullsOf.set(key, await get(`/repos/${file.repo}/commits/${commit.sha}/pulls`));
      for (const pr of pullsOf.get(key).filter((p) => p.merged_at)) {
        const id = `${file.repo}#${pr.number}`;
        touched.set(id, (touched.get(id) ?? new Set()).add(file.path));
      }
    }
  }
  return touched;
}

export async function collectPullRequests(get, scores, commits) {
  const rows = [];
  for (const [id, paths] of await touchedByPullRequest(get, scores, commits)) {
    const [repo, number] = id.split("#");
    rows.push(prRow(repo, await get(`/repos/${repo}/pulls/${number}`), paths));
  }
  return rows;
}

runIfMain(import.meta.url, async () => {
  const rows = await collectPullRequests(githubClient(process.env.GITHUB_TOKEN), readCsv("scores.csv"), readCsv("commits.csv"));
  writeCsv("prs.csv", rows);
  console.log(`prs.csv: ${rows.length} merged pull requests`);
});
