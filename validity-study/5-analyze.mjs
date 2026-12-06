// Step 5: does a low MergeGrade score predict a defect fix in the next 90 days? Reads
// outcomes.csv and writes results.md (analysis.mjs holds the statistics).
//   node 5-analyze.mjs
import { writeFileSync } from "node:fs";
import { resultsMarkdown } from "./analysis.mjs";
import { readCsv } from "./csv.mjs";
import { runIfMain } from "./main.mjs";

runIfMain(import.meta.url, async () => {
  writeFileSync("results.md", resultsMarkdown(readCsv("outcomes.csv")));
  console.log("results.md written");
});
