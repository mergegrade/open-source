// JITTER-PREREGISTRATION.md: score each file in jitter-files.csv three more times (noCache), one request
// at a time. Resumable.  INTERNAL_TOKEN=$(cat ~/.mergegrade-internal-token) node jitter-score.mjs <data-dir> [base-url]
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseCsv } from "../validity-study/csv.mjs";
import { languageName, score } from "./v6-score.mjs";

const OUT = "jitter-scores.jsonl";
const data = process.argv[2];
const base = process.argv[3] ?? "https://app.mergegrade.dev";
const token = process.env.INTERNAL_TOKEN;
if (!data || !token) throw new Error("usage: INTERNAL_TOKEN=… node jitter-score.mjs <data-dir> [base-url]");
const files = parseCsv(readFileSync("jitter-files.csv", "utf8"));
const done = new Set(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l).key) : []);
for (let rep = 1; rep <= 3; rep++) {
  for (const r of files) {
    const key = `${r.model_id}:${r.task_id}:${rep}`;
    if (done.has(key)) continue;
    const name = languageName(r.language, r.reviewed_file);
    const source = readFileSync(join(data, "after", r.model_id, r.task_id, r.reviewed_file), "utf8");
    const result = await score(base, token, r.reviewed_file, source, name);
    appendFileSync(OUT, JSON.stringify({ key, rep, band: r.band, ...result, at: new Date().toISOString() }) + "\n");
  }
  console.log(`${new Date().toISOString()} repeat ${rep} done`);
}
