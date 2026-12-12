// T2 (T2-PREREGISTRATION.md): score with the local engine (wrangler dev on mergegrade-app main 7e9b032).
//   ENGINE=7e9b032 INTERNAL_TOKEN=<local dev token> node t2-score.mjs check|clean ~/Programming/e1-data [base-url]
//   check: rescore the first 10 sampled originals, to compare with E1's production scores (±0.1)
//   clean: score every valid cleanup
//   → t2-scores.jsonl (key, id, version, engine, status, score, criteria, lines, inputTokens, ms; no source)
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import { parseCsv } from "../validity-study/csv.mjs";
import { score } from "./v6-score.mjs";

const OUT = "t2-scores.jsonl";
const CHECK_FILES = 10;

const [phase, data, base = "http://127.0.0.1:8787"] = process.argv.slice(2);
const token = process.env.INTERNAL_TOKEN;
const engine = process.env.ENGINE;
if (!["check", "clean"].includes(phase) || !data || !token || !engine) throw new Error("usage: ENGINE=… INTERNAL_TOKEN=… node t2-score.mjs check|clean <data-dir> [base-url]");

const files = Object.fromEntries(parseCsv(readFileSync("e1-files.csv", "utf8")).map((f) => [f.id, f]));
const sampled = JSON.parse(execFileSync("uv", ["run", "-q", "--python", "3.12", "--with", "pygments==2.19.2", "--with", "lizard==1.17.31", "python3", "-c",
  "import json,sys;from pathlib import Path;from t2_prepare import sample;print(json.dumps([f['id'] for f in sample(Path(sys.argv[1]))]))", data], { encoding: "utf8" }));
const jobs = phase === "check"
  ? sampled.slice(0, CHECK_FILES).map((id) => ({ id, version: "original_check", disk: join(data, "src", id, files[id].path) }))
  : parseCsv(readFileSync("t2-cleanups.csv", "utf8")).filter((r) => r.status === "ok").map((r) => ({ id: r.id, version: "clean", disk: join(data, "t2", "clean", r.id, files[r.id].path) }));
const done = new Set(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)).filter((r) => r.engine === engine).map((r) => r.key) : []);
for (const j of jobs) {
  const key = `${j.id}:${j.version}`;
  if (done.has(key)) continue;
  const r = await score(base, token, files[j.id].path, readFileSync(j.disk, "utf8"));
  appendFileSync(OUT, JSON.stringify({ key, id: j.id, version: j.version, engine, ...r, at: new Date().toISOString() }) + "\n");
  console.log(key, r.status, r.score ?? "");
}
