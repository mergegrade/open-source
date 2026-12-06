// M2b step 8 (operator only): reads the cached criterion judgments of the graded files.
//   node 8-criteria.mjs sql                 # writes criteria-query.sql from blobs.csv
//   npx wrangler d1 execute mergegrade-prod --remote --json --command "$(cat validity-study/criteria-query.sql)" > criteria.json
//   (--file returns only a summary, not the rows)
//   node 8-criteria.mjs csv criteria.json   # writes criteria.csv
import { readFileSync, writeFileSync } from "node:fs";
import { criteriaQuery, criteriaRows, newestJudgments } from "./criteria.mjs";
import { readCsv, writeCsv } from "./csv.mjs";
import { StudyError } from "./errors.mjs";
import { runIfMain } from "./main.mjs";

function readExport(path) {
  try {
    return JSON.parse(readFileSync(path, "utf8"));
  } catch {
    throw new StudyError(path, "not the JSON that `wrangler d1 execute --json` writes");
  }
}

runIfMain(import.meta.url, async () => {
  const [mode, path = "criteria.json"] = process.argv.slice(2);
  const blobs = readCsv("blobs.csv");
  if (mode === "sql") {
    writeFileSync("criteria-query.sql", criteriaQuery(blobs));
    console.log(`criteria-query.sql: ${new Set(blobs.map((b) => b.blob)).size} blobs`);
    return;
  }
  if (mode !== "csv") throw new StudyError("8-criteria", "say `sql` or `csv <export.json>`");
  const rows = criteriaRows(blobs, newestJudgments(readExport(path)));
  writeCsv("criteria.csv", rows);
  console.log(`criteria.csv: ${rows.length} of ${blobs.length} files have cached criteria`);
});
