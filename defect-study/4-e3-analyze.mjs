// Step 4: E3. Reads prs.csv and a labels file, writes results-e3.md. Since 2026-12-07 the labels are
// labels-issue.csv: the 40-pair check of LLM verdicts scored 75%, below the preregistered 85%, so
// the preregistered fallback (fixes linked to a defect-labelled issue) applies.
//   node 4-e3-analyze.mjs [labels-issue.csv]
import { writeFileSync } from "node:fs";
import { readCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { e3Markdown, toStudyPrs } from "./e3.mjs";

runIfMain(import.meta.url, async () => {
  const prs = toStudyPrs(readCsv("prs.csv"), readCsv(process.argv[2] ?? "labels-issue.csv"));
  writeFileSync("results-e3.md", e3Markdown(prs));
  console.log(`results-e3.md written (${prs.length} pull requests)`);
});
