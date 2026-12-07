// Step 16: refits M2's total-score model with prior-90-day activity and writes results-prior.md.
//   node 16-prior-refit.mjs
import { writeFileSync } from "node:fs";
import { readCsv } from "./csv.mjs";
import { runIfMain } from "./main.mjs";
import { priorMarkdown, priorRefit, toPriorFiles } from "./prior-refit.mjs";

runIfMain(import.meta.url, async () => {
  const result = priorRefit(toPriorFiles(readCsv("outcomes.csv"), readCsv("prior.csv")));
  writeFileSync("results-prior.md", priorMarkdown(result));
  console.log(`results-prior.md written (${result.n} files)`);
});
