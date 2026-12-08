// X2 step 19: the preregistered analysis of x2-changes.csv. Writes results-x2.md.
//   node 19-x2-analyze.mjs
import { writeFileSync } from "node:fs";
import { readCsv } from "./csv.mjs";
import { runIfMain } from "./main.mjs";
import { analyze, toEvents, x2Markdown } from "./x2.mjs";

runIfMain(import.meta.url, async () => {
  const events = toEvents(readCsv("x2-changes.csv"), {
    scores: readCsv("scores.csv"),
    prior: readCsv("prior.csv"),
    lookback: readCsv("lookback.csv"),
    criteria: readCsv("criteria.csv"),
  });
  const markdown = x2Markdown(analyze(events));
  writeFileSync("results-x2.md", markdown);
  console.log(markdown);
});
