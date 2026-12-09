// V3 step 3: join scores and labels into data-v3/v3-data.csv for v3_analyze.py (not committed).
//   node v3-join.mjs [data-v3]
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { formatCsv, parseCsv } from "../validity-study/csv.mjs";

export function joinRows(files, labels, scores) {
  const expert = new Map(labels.map((l) => [l.file, l.expert]));
  const score = new Map(scores.map((s) => [s.file, s]));
  return files.map((f) => {
    const s = score.get(f.file);
    const ok = s?.status === "scored";
    return { file: f.file, project: f.project, lines: s?.lines ?? "", expert: expert.get(f.file), score: ok ? s.score : "", llm: ok ? s.llm : "" };
  });
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const data = process.argv[2] ?? "data-v3";
  const scores = readFileSync("v3-scores.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l));
  const rows = joinRows(parseCsv(readFileSync("v3-files.csv", "utf8")), parseCsv(readFileSync(join(data, "v3-labels.csv"), "utf8")), scores);
  writeFileSync(join(data, "v3-data.csv"), formatCsv(rows));
  console.log(`${rows.length} rows, ${rows.filter((r) => r.score !== "").length} scored`);
}
