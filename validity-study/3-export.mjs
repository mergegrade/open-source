// Step 3: turns the study grades exported from MergeGrade's D1 into scores.csv (repo, sha, path,
// score, lines), named as in commits.csv. Run the README's SELECT with `wrangler d1 execute ... --json > grades.json`.
//   node 3-export.mjs grades.json
import { readFileSync } from "node:fs";
import { readCsv, writeCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { runIfMain } from "./main.mjs";
import { scoredRows } from "./study.mjs";

runIfMain(import.meta.url, async () => {
  const path = process.argv[2] ?? "grades.json";
  let exported;
  try {
    exported = JSON.parse(readFileSync(path, "utf8"));
  } catch {
    throw new StudyError(path, "not the JSON that `wrangler d1 execute --json` writes");
  }
  const rows = scoredRows(exported, readCsv("commits.csv"));
  writeCsv("scores.csv", rows);
  console.log(`scores.csv: ${rows.length} graded files`);
});
