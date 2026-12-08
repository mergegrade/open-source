// X1 step 7: the preregistered main analysis from main.csv (see main-analysis.mjs). Writes
// results-main.md.
//   node 7-analyze-main.mjs
import { writeFileSync } from "node:fs";
import { readCsv } from "./csv.mjs";
import { mainMarkdown } from "./main-analysis.mjs";
import { runIfMain } from "./main.mjs";

runIfMain(import.meta.url, async () => {
  const md = mainMarkdown(readCsv("main.csv"));
  writeFileSync("results-main.md", md);
  console.log(md);
});
