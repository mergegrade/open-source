// J0/J1 scoring (JAVA-PREREGISTRATION.md). Same files and endpoint as V3, one request at a time,
// noCache, resumable.
//   --drift     first 20 files with the V3 request (languageName "Java"), before D-126 deploys
//   --baseline  all files with the V3 request, before D-126 deploys (only if the drift check fails)
//   (default)   all files with no languageName, after D-126: the .java path gives Java wording
//   INTERNAL_TOKEN=$(cat ~/.mergegrade-internal-token) node j1-score.mjs <dataset-dir> [--drift|--baseline] [base-url]
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseCsv } from "../validity-study/csv.mjs";
import { score } from "./v3-score.mjs";

const DRIFT_FILES = 20;

/** What a mode scores: output file, request extras, and which files. */
export function plan(mode, files) {
  const byId = [...files].sort((a, b) => a.file.localeCompare(b.file));
  if (mode === "--drift") return { out: "j1-drift.jsonl", extra: { languageName: "Java" }, files: byId.slice(0, DRIFT_FILES) };
  if (mode === "--baseline") return { out: "j1-baseline.jsonl", extra: { languageName: "Java" }, files: byId };
  return { out: "j1-scores.jsonl", extra: {}, files: byId };
}

/** Drift check: files whose drift total differs from the V3 total (empty = V3 is the baseline). */
export function drifted(drift, v3) {
  const before = new Map(v3.map((r) => [r.file, r.score]));
  return drift.filter((r) => before.get(r.file) !== r.score).map((r) => ({ file: r.file, v3: before.get(r.file), now: r.score }));
}

const readJsonl = (path) => (existsSync(path) ? readFileSync(path, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);

if (import.meta.url === `file://${process.argv[1]}`) {
  const [dir, ...rest] = process.argv.slice(2);
  const mode = rest.find((a) => a.startsWith("--")) ?? "";
  const base = rest.find((a) => !a.startsWith("--")) ?? "https://app.mergegrade.dev";
  const token = process.env.INTERNAL_TOKEN;
  if (!dir || !token) throw new Error("usage: INTERNAL_TOKEN=... node j1-score.mjs <dataset-dir> [--drift|--baseline] [base-url]");
  const p = plan(mode, parseCsv(readFileSync("v3-files.csv", "utf8")));
  const done = new Set(readJsonl(p.out).map((r) => r.file));
  const todo = p.files.filter((f) => !done.has(f.file));
  console.log(`${p.out}: ${todo.length} files to score (${done.size} done)`);
  for (const [i, f] of todo.entries()) {
    const r = await score(base, token, f.source, readFileSync(join(dir, f.source), "utf8"), p.extra);
    appendFileSync(p.out, JSON.stringify({ file: f.file, project: f.project, ...r, at: new Date().toISOString() }) + "\n");
    if (i % 20 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${todo.length} ${f.file} ${r.status} ${r.score}`);
  }
  if (mode === "--drift") {
    const diff = drifted(readJsonl(p.out), readJsonl("v3-scores.jsonl"));
    console.log(diff.length ? `DRIFT in ${diff.length} files: ${JSON.stringify(diff)} → run --baseline before D-126 deploys` : "no drift: v3-scores.jsonl is the baseline");
  }
  console.log("done");
}
