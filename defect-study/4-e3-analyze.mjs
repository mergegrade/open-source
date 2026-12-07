// Step 4: E3. Reads prs.csv and labels.csv, writes results-e3.md.
//   node 4-e3-analyze.mjs
import { writeFileSync } from "node:fs";
import { readCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { e3Markdown, toStudyPrs } from "./e3.mjs";

runIfMain(import.meta.url, async () => {
  const prs = toStudyPrs(readCsv("prs.csv"), readCsv("labels.csv"));
  writeFileSync("results-e3.md", e3Markdown(prs));
  console.log(`results-e3.md written (${prs.length} pull requests)`);
});
