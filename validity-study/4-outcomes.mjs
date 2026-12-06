// Step 4: for every graded file, the commits that touched it in the OUTCOME_DAYS after AS_OF on
// the default branch, and how many of them were defect fixes (FIX_MESSAGE). Writes outcomes.csv.
// A file renamed or moved in that window loses its later history: a known undercount.
//   GITHUB_TOKEN=... node 4-outcomes.mjs
import { AS_OF, FIX_MESSAGE, OUTCOME_END, github, readCsv, writeCsv } from "./lib.mjs";

const branches = new Map(readCsv("commits.csv").map((c) => [c.repo, c.branch]));

/** Every commit on `branch` touching `path` in the outcome window, following GitHub's pages. */
async function commitsTouching(repo, branch, path) {
  const out = [];
  for (let page = 1; ; page++) {
    const query = `sha=${encodeURIComponent(branch)}&path=${encodeURIComponent(path)}&since=${AS_OF}&until=${OUTCOME_END}&per_page=100&page=${page}`;
    const batch = await github(`/repos/${repo}/commits?${query}`);
    out.push(...batch);
    if (batch.length < 100) return out;
  }
}

const rows = [];
for (const file of readCsv("scores.csv")) {
  const commits = await commitsTouching(file.repo, branches.get(file.repo), file.path);
  const fixes = commits.filter((c) => FIX_MESSAGE.test(c.commit.message)).length;
  rows.push({ ...file, commits: commits.length, fixes, fixed: fixes > 0 ? 1 : 0 });
}
writeCsv("outcomes.csv", rows);
console.log(`${rows.length} files, ${rows.filter((r) => r.fixed).length} with a fix commit`);
