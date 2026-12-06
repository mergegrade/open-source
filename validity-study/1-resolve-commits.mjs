// Step 1: the commit each repository's default branch was at on AS_OF. Writes commits.csv.
//   GITHUB_TOKEN=... node 1-resolve-commits.mjs
import { writeCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { githubClient } from "./github.mjs";
import { runIfMain } from "./main.mjs";
import { AS_OF, readRepos } from "./study.mjs";

/** One row per repository: its default branch and the last commit on it before AS_OF. */
export async function resolveCommits(get, repos) {
  const rows = [];
  for (const repo of repos) {
    const { default_branch: branch } = await get(`/repos/${repo}`);
    const [commit] = await get(`/repos/${repo}/commits?sha=${encodeURIComponent(branch)}&until=${AS_OF}&per_page=1`);
    if (!commit) throw new StudyError(repo, `no commit before ${AS_OF}`);
    rows.push({ repo, branch, sha: commit.sha, committed: commit.commit.committer.date });
  }
  return rows;
}

runIfMain(import.meta.url, async () => {
  const rows = await resolveCommits(githubClient(process.env.GITHUB_TOKEN), readRepos());
  writeCsv("commits.csv", rows);
  console.log(`commits.csv: ${rows.length} repositories`);
});
