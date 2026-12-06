// H4 step 13: joins outcomes, prior activity, patterns and criteria, writes results-patterns.md.
//   node 13-patterns-analyze.mjs
import { writeFileSync } from "node:fs";
import { readCsv } from "./csv.mjs";
import { runIfMain } from "./main.mjs";
import { patternsMarkdown, toPatternFiles } from "./patterns.mjs";

runIfMain(import.meta.url, async () => {
  const files = toPatternFiles(readCsv("outcomes.csv"), readCsv("prior.csv"), readCsv("patterns.csv"), readCsv("criteria.csv"));
  writeFileSync("results-patterns.md", patternsMarkdown(files));
  console.log(`results-patterns.md written (${files.length} files)`);
});
