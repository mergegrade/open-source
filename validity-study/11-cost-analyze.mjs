// M2c step 11: reads prs.csv and scores.csv and writes results-cost.md.
//   node 11-cost-analyze.mjs
import { writeFileSync } from "node:fs";
import { costMarkdown, toPullRequests } from "./cost.mjs";
import { readCsv } from "./csv.mjs";
import { runIfMain } from "./main.mjs";

runIfMain(import.meta.url, async () => {
  const prs = toPullRequests(readCsv("prs.csv"), readCsv("scores.csv"));
  writeFileSync("results-cost.md", costMarkdown(prs));
  console.log(`results-cost.md written (${prs.length} pull requests)`);
});
