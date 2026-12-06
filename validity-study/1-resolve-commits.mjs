// Step 1: the commit each repository's default branch was at on AS_OF. Writes commits.csv.
//   GITHUB_TOKEN=... node 1-resolve-commits.mjs
import { AS_OF, github, readRepos, writeCsv } from "./lib.mjs";

const rows = [];
for (const repo of readRepos()) {
  const { default_branch: branch } = await github(`/repos/${repo}`);
  const [commit] = await github(`/repos/${repo}/commits?sha=${encodeURIComponent(branch)}&until=${AS_OF}&per_page=1`);
  if (!commit) throw new Error(`${repo} has no commit before ${AS_OF}`);
  rows.push({ repo, branch, sha: commit.sha, committed: commit.commit.committer.date });
  console.log(repo, commit.sha);
}
writeCsv("commits.csv", rows);
