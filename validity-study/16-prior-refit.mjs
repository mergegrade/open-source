// Step 16: refits M2's total-score model with prior-90-day activity and writes results-prior.md.
// When lookback.csv (step 17) exists, it also refits on the files with a full 90-day lookback.
//   node 16-prior-refit.mjs
import { existsSync, writeFileSync } from "node:fs";
import { readCsv } from "./csv.mjs";
import { fullLookbackKeys } from "./lookback.mjs";
import { runIfMain } from "./main.mjs";
import { lookbackGroups, priorMarkdown, priorRefit, toPriorFiles } from "./prior-refit.mjs";

runIfMain(import.meta.url, async () => {
  const keys = existsSync("lookback.csv") ? fullLookbackKeys(readCsv("lookback.csv")) : null;
  const files = toPriorFiles(readCsv("outcomes.csv"), readCsv("prior.csv"), keys);
  const result = priorRefit(files);
  const lookback = keys ? { groups: lookbackGroups(files), full: priorRefit(files.filter((f) => f.fullLookback)) } : null;
  writeFileSync("results-prior.md", priorMarkdown(result, lookback));
  console.log(`results-prior.md written (${result.n} files${keys ? `, ${lookback.full.n} with a full lookback` : ""})`);
});
