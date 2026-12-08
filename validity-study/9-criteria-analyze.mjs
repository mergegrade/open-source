// M2b step 9: joins outcomes.csv, criteria.csv and prior.csv and writes results-criteria.md.
//   node 9-criteria-analyze.mjs
import { writeFileSync } from "node:fs";
import { criteriaMarkdown } from "./criteria-analysis.mjs";
import { joinFiles } from "./criteria.mjs";
import { readCsv } from "./csv.mjs";
import { runIfMain } from "./main.mjs";

runIfMain(import.meta.url, async () => {
  const outcomes = readCsv("outcomes.csv");
  const criteria = readCsv("criteria.csv");
  const rows = joinFiles(outcomes, criteria, readCsv("prior.csv"));
  writeFileSync("results-criteria.md", criteriaMarkdown(rows, { outcomes: outcomes.length, criteria: criteria.length }));
  console.log(`results-criteria.md written (${rows.length} files)`);
});
