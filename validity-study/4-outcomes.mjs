// Step 4: for every graded file, the commits that touched it in the OUTCOME_DAYS after AS_OF on
// the default branch, and how many were defect fixes (FIX_MESSAGE). Writes outcomes.csv.
// A file renamed or moved in that window loses its later history: a known undercount.
//   GITHUB_TOKEN=... node 4-outcomes.mjs
import { readCsv, writeCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { allPages, githubClient } from "./github.mjs";
import { runIfMain } from "./main.mjs";
import { outcomeOf, windowQuery } from "./study.mjs";

/** Each scored file with its commit count, fix count and fixed flag. */
export async function outcomes(get, scores, commits) {
  const branches = new Map(commits.map((c) => [c.repo, c.branch]));
  const rows = [];
  for (const file of scores) {
    const branch = branches.get(file.repo);
    if (!branch) throw new StudyError(file.repo, "missing from commits.csv; run step 1 again");
    const touched = await allPages(get, `/repos/${file.repo}/commits?${windowQuery(branch, file.path)}`);
    rows.push(outcomeOf(file, touched.map((c) => c.commit.message)));
  }
  return rows;
}

runIfMain(import.meta.url, async () => {
  const rows = await outcomes(githubClient(process.env.GITHUB_TOKEN), readCsv("scores.csv"), readCsv("commits.csv"));
  writeCsv("outcomes.csv", rows);
  console.log(`outcomes.csv: ${rows.length} files, ${rows.filter((r) => r.fixed).length} with a fix commit`);
});
