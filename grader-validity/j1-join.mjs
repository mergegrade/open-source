// J1 step 3: join J1 scores, baseline scores and expert labels into data-v3/j1-data.csv for
// j1_analyze.py (not committed). The baseline is j1-baseline.jsonl when the drift check made one,
// else v3-scores.jsonl (JAVA-PREREGISTRATION.md, J0).
//   node j1-join.mjs [data-v3]
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";
import { joinRows } from "./v3-join.mjs";

const readJsonl = (path) => readFileSync(path, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l));

/** J1 rows with the baseline's score, llm and the three re-worded criteria beside them. */
export function joinJ1(files, labels, j1, baseline) {
  const before = joinRows(files, labels, baseline);
  const criteriaOf = (scores) => new Map(scores.map((s) => [s.file, s.criteria ?? {}]));
  const [now, then] = [criteriaOf(j1), criteriaOf(baseline)];
  return joinRows(files, labels, j1).map((r, i) => {
    const row = { ...r, base_score: before[i].score, base_llm: before[i].llm };
    for (const c of ["types", "error_handling", "testability", "unchecked_casts"]) {
      row[c] = now.get(r.file)?.[c] ?? "";
      row[`base_${c}`] = then.get(r.file)?.[c] ?? "";
    }
    return row;
  });
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const data = process.argv[2] ?? "data-v3";
  const baselineFile = existsSync("j1-baseline.jsonl") ? "j1-baseline.jsonl" : "v3-scores.jsonl";
  const rows = joinJ1(
    parseCsv(readFileSync("v3-files.csv", "utf8")),
    parseCsv(readFileSync(join(data, "v3-labels.csv"), "utf8")),
    readJsonl("j1-scores.jsonl"),
    readJsonl(baselineFile),
  );
  writeFileSync(join(data, "j1-data.csv"), formatCsv(rows));
  console.log(`${rows.length} rows, ${rows.filter((r) => r.score !== "" && r.base_score !== "").length} scored by both; baseline ${baselineFile}`);
}
