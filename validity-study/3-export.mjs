// Step 3: turns the study grades exported from MergeGrade's D1 into scores.csv (repo, sha, path,
// score, lines). Run the README's SELECT with `wrangler d1 execute ... --json > grades.json`.
//   node 3-export.mjs grades.json
import { readFileSync } from "node:fs";
import { writeCsv } from "./lib.mjs";

const [result] = JSON.parse(readFileSync(process.argv[2] ?? "grades.json", "utf8"));
const rows = (result?.results ?? []).filter((r) => r.score !== null);
writeCsv("scores.csv", rows.map(({ repo, sha, path, score, lines }) => ({ repo, sha, path, score, lines })));
console.log(`${rows.length} graded files`);
