// V6 step 2 (V6-GCB-PREREGISTRATION.md): score the before file of each task and the after file of each
// run with the production engine (noCache), one request at a time. TypeScript/JavaScript take the
// product path; every other language the research path with languageName (D-125). Resumable.
//   INTERNAL_TOKEN=$(cat ~/.mergegrade-internal-token) node v6-score.mjs ~/Programming/goodcodebench-data [base-url]
//   → v6-scores.jsonl (one row per scored version: key, side, status, score, criteria, lines, inputTokens, ms)
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseCsv } from "../validity-study/csv.mjs";
import { summary } from "./v3-score.mjs";

const OUT = "v6-scores.jsonl";
const PRODUCT = /\.(ts|tsx|js|jsx|mjs|cjs)$/;

/** The languageName sent for a file, or undefined for the product path. "C/C++" files are C for .c, else C++. */
export function languageName(language, path) {
  if (PRODUCT.test(path)) return undefined;
  if (language === "C/C++") return /\.c$/.test(path) ? "C" : "C++";
  return language;
}

export async function score(base, token, path, source, name) {
  for (let attempt = 1; ; attempt++) {
    const started = Date.now();
    const res = await fetch(`${base}/internal/score-file`, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: JSON.stringify({ path, source, noCache: true, ...(name ? { languageName: name } : {}) }),
    });
    if (res.ok) {
      const result = (await res.json()).result;
      return { ...summary(result), reason: result.reason, inputTokens: result.inputTokens ?? null, ms: Date.now() - started };
    }
    if (res.status === 413) return { status: "too_large" };
    if (attempt >= 3) throw new Error(`${res.status} scoring ${path}`);
    await new Promise((r) => setTimeout(r, 5000 * attempt));
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const data = process.argv[2];
  const base = process.argv[3] ?? "https://app.mergegrade.dev";
  const token = process.env.INTERNAL_TOKEN;
  if (!data || !token) throw new Error("usage: INTERNAL_TOKEN=… node v6-score.mjs <data-dir> [base-url]");
  const runs = parseCsv(readFileSync("v6-runs.csv", "utf8"));
  const jobs = [];
  const seenTask = new Set();
  for (const r of runs) {
    if (r.before_sha256 && !seenTask.has(r.task_id)) {
      seenTask.add(r.task_id);
      jobs.push({ key: `before:${r.task_id}`, side: "before", file: join(data, "before", r.task_id, r.reviewed_file), r });
    }
    if (r.after_sha256) jobs.push({ key: `after:${r.model_id}:${r.task_id}`, side: "after", file: join(data, "after", r.model_id, r.task_id, r.reviewed_file), r });
  }
  const done = new Set(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l).key) : []);
  const todo = jobs.filter((j) => !done.has(j.key));
  console.log(`${todo.length} versions to score (${done.size} done, ${jobs.length} in all)`);
  for (const [i, j] of todo.entries()) {
    const name = languageName(j.r.language, j.r.reviewed_file);
    const result = await score(base, token, j.r.reviewed_file, readFileSync(j.file, "utf8"), name);
    appendFileSync(OUT, JSON.stringify({ key: j.key, side: j.side, languageName: name ?? null, ...result, at: new Date().toISOString() }) + "\n");
    if (i % 50 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${todo.length} ${j.r.language} ${result.status}`);
  }
  console.log("done");
}
