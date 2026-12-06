// Step 2: asks MergeGrade to grade each repository at its study commit (source 'study', D-115).
// Grades finish within minutes and are kept 7 days: export them (README, step 3) the same week.
//   MERGEGRADE_INTERNAL_TOKEN=... node 2-grade.mjs [https://app.mergegrade.dev]
import { readCsv } from "./lib.mjs";

const origin = process.argv[2] ?? "https://app.mergegrade.dev";
const token = process.env.MERGEGRADE_INTERNAL_TOKEN;
if (!token) throw new Error("set MERGEGRADE_INTERNAL_TOKEN (the operator token)");

for (const { repo, sha } of readCsv("commits.csv")) {
  const res = await fetch(`${origin}/internal/public-grade`, {
    method: "POST",
    headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
    body: JSON.stringify({ repo, sha }),
  });
  console.log(repo, res.status, await res.text());
}
