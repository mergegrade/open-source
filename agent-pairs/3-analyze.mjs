// X1 step 3: the pilot summary from pilot.csv. Writes results-pilot.md.
//   node 3-analyze.mjs
import { writeFileSync } from "node:fs";
import { readCsv } from "./csv.mjs";
import { runIfMain } from "./main.mjs";
import { pilotMarkdown } from "./x1.mjs";

runIfMain(import.meta.url, async () => {
  const md = pilotMarkdown(readCsv("pilot.csv"));
  writeFileSync("results-pilot.md", md);
  console.log(md);
});
