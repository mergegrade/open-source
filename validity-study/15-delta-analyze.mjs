// H6 step 15: reads deltas.csv and writes results-delta.md.
//   node 15-delta-analyze.mjs
import { writeFileSync } from "node:fs";
import { readCsv } from "./csv.mjs";
import { deltaMarkdown, toDeltaFiles } from "./delta.mjs";
import { runIfMain } from "./main.mjs";

runIfMain(import.meta.url, async () => {
  const page = deltaMarkdown(toDeltaFiles(readCsv("deltas.csv")));
  writeFileSync("results-delta.md", page);
  console.log(page);
});
