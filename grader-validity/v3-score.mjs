// V3 step 2 (V3-PREREGISTRATION.md): score every Java file listed in v3-files.csv (file, project,
// source = path to the file under the dataset folder) with the production engine, as Java
// (languageName, D-125), noCache, one request at a time. Resumable; v3-scores.jsonl records the
// time of each request.
//   INTERNAL_TOKEN=$(cat ~/.mergegrade-internal-token) node v3-score.mjs <dataset-dir> [base-url]
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseCsv } from "../validity-study/csv.mjs";

const OUT = process.env.V3_OUT ?? "v3-scores.jsonl"; // V3_OUT: the 2026-12-14 recheck writes v3-recheck-scores.jsonl

export function summary(result) {
  const llm = Object.entries(result.criteria ?? {}).filter(([k]) => k !== "file_length" && k !== "unchecked_casts").map(([, v]) => Number(v?.score ?? v));
  return { status: result.status, score: result.score ?? null, llm: llm.length ? llm.reduce((a, b) => a + b, 0) / llm.length : null, criteria: result.criteria ?? null, lines: result.lines };
}

async function score(base, token, path, source) {
  for (let attempt = 1; ; attempt++) {
    const res = await fetch(`${base}/internal/score-file`, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: JSON.stringify({ path, source, noCache: true, languageName: "Java" }),
    });
    if (res.ok) return summary((await res.json()).result);
    if (attempt >= 3) throw new Error(`${res.status} scoring ${path}`);
    await new Promise((r) => setTimeout(r, 5000 * attempt));
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const dir = process.argv[2];
  const base = process.argv[3] ?? "https://app.mergegrade.dev";
  const token = process.env.INTERNAL_TOKEN;
  if (!dir || !token) throw new Error("usage: INTERNAL_TOKEN=... node v3-score.mjs <dataset-dir> [base-url]");
  const files = parseCsv(readFileSync("v3-files.csv", "utf8"));
  const done = new Set(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l).file) : []);
  const todo = files.filter((f) => !done.has(f.file));
  console.log(`${todo.length} files to score (${done.size} done)`);
  for (const [i, f] of todo.entries()) {
    const r = await score(base, token, f.source, readFileSync(join(dir, f.source), "utf8"));
    appendFileSync(OUT, JSON.stringify({ file: f.file, project: f.project, ...r, at: new Date().toISOString() }) + "\n");
    if (i % 20 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${todo.length} ${f.file} ${r.status} ${r.score}`);
  }
  console.log("done");
}
