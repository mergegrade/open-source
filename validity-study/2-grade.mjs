// Step 2: asks MergeGrade to grade each repository at its study commit (source 'study', D-115).
// Grades finish within minutes and are kept 7 days: export them (README, step 3) the same week.
//   MERGEGRADE_INTERNAL_TOKEN=... node 2-grade.mjs [https://app.mergegrade.dev]
import { readCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { runIfMain } from "./main.mjs";

/** Requests a study grade for each commit; returns MergeGrade's answer per repository. Stops at
 *  the first refusal (bad token, unknown repository, daily cap), since later ones would fail too. */
export async function requestGrades(commits, { origin, token, fetcher = fetch }) {
  if (!token) throw new StudyError("MergeGrade", "set MERGEGRADE_INTERNAL_TOKEN (the operator token)");
  const answers = [];
  for (const { repo, sha } of commits) {
    const res = await fetcher(`${origin}/internal/public-grade`, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: JSON.stringify({ repo, sha }),
    });
    const body = await res.text();
    if (res.status !== 200) throw new StudyError("MergeGrade", `${res.status} for ${repo}: ${body}`);
    answers.push({ repo, body });
  }
  return answers;
}

runIfMain(import.meta.url, async () => {
  const answers = await requestGrades(readCsv("commits.csv"), { origin: process.argv[2] ?? "https://app.mergegrade.dev", token: process.env.MERGEGRADE_INTERNAL_TOKEN });
  for (const a of answers) console.log(a.repo, a.body);
});
