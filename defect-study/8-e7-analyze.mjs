// E7 step 8: reads e7-units.csv (and e7-events.csv for the judged splits) and writes
// results-e7.md. Only splits judged behaviour-preserving (`kept` = 1 in e7-judged.csv, when that
// file exists) are used.
//   node 8-e7-analyze.mjs
import { existsSync, writeFileSync } from "node:fs";
import { readCsv } from "../validity-study/csv.mjs";
import { runIfMain } from "../validity-study/main.mjs";
import { e7Markdown, toUnits } from "./e7-report.mjs";

runIfMain(import.meta.url, async () => {
  const judged = existsSync("e7-judged.csv") ? new Set(readCsv("e7-judged.csv").filter((j) => j.kept === "1").map((j) => j.event)) : null;
  const units = toUnits(readCsv("e7-units.csv")).filter((u) => !judged || judged.has(u.event));
  writeFileSync("results-e7.md", e7Markdown(units));
  console.log(`results-e7.md written (${new Set(units.map((u) => u.event)).size} splits)`);
});
