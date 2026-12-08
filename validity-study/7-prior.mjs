// M2b step 7: how busy each graded file was before grading, the commits that touched it in the
// 90 days up to AS_OF. Writes prior.csv (repo, path, priorCommits).
//   GITHUB_TOKEN=... node 7-prior.mjs
import { readCsv, writeCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { allPages, githubClient } from "./github.mjs";
import { runIfMain } from "./main.mjs";
import { priorQuery } from "./study.mjs";

export async function priorActivity(get, scores, commits) {
  const branches = new Map(commits.map((c) => [c.repo, c.branch]));
  const rows = [];
  for (const file of scores) {
    const branch = branches.get(file.repo);
    if (!branch) throw new StudyError(file.repo, "missing from commits.csv; run step 1 again");
    const touched = await allPages(get, `/repos/${file.repo}/commits?${priorQuery(branch, file.path)}`);
    rows.push({ repo: file.repo, path: file.path, priorCommits: touched.length });
  }
  return rows;
}

runIfMain(import.meta.url, async () => {
  const rows = await priorActivity(githubClient(process.env.GITHUB_TOKEN), readCsv("scores.csv"), readCsv("commits.csv"));
  writeCsv("prior.csv", rows);
  console.log(`prior.csv: ${rows.length} files`);
});
