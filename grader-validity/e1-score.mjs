// E1 step 3 (E1-PREREGISTRATION.md): score each original file and its form-only variants with the
// production engine (POST /internal/score-file, noCache), one request at a time. The engine is
// deterministic (results-jitter.md), so each version is scored once. Resumable. Stops before the
// running cost passes US$3 (input tokens at V6's rate: US$2.74 for 11.4M tokens).
//   INTERNAL_TOKEN=$(cat ~/.mergegrade-internal-token) node e1-score.mjs ~/Programming/e1-data [base-url]
//   → e1-scores.jsonl (key, id, version, path, status, score, criteria, lines, inputTokens, ms; no source)
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseCsv } from "../validity-study/csv.mjs";
import { partPath } from "./e1-transform.mjs";
import { score } from "./v6-score.mjs";

const OUT = "e1-scores.jsonl";
export const USD_PER_TOKEN = 2.74 / 11_400_000;
export const CAP_USD = 3;

/** Every version to score for one file: [version, path, file on disk]. */
export function versions(data, file, transforms) {
  const out = [["original", file.path, join(data, "src", file.id, file.path)]];
  for (const t of transforms.filter((t) => t.id === file.id && t.status === "ok")) {
    const v = t.transform;
    out.push([v === "S1" ? "S1_main" : v, file.path, join(data, "variants", file.id, v, "main", file.path)]);
    if (v === "S1") out.push(["S1_part", partPath(file.path), join(data, "variants", file.id, v, "part", partPath(file.path))]);
  }
  return out;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const data = process.argv[2];
  const base = process.argv[3] ?? "https://app.mergegrade.dev";
  const token = process.env.INTERNAL_TOKEN;
  if (!data || !token) throw new Error("usage: INTERNAL_TOKEN=… node e1-score.mjs <data-dir> [base-url]");
  const files = parseCsv(readFileSync("e1-files.csv", "utf8"));
  const transforms = parseCsv(readFileSync("e1-transforms.csv", "utf8"));
  const prior = existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];
  const done = new Set(prior.map((r) => r.key));
  let tokens = prior.reduce((s, r) => s + (r.inputTokens ?? 0), 0);
  const todo = files.flatMap((f) => versions(data, f, transforms).map(([version, path, disk]) => ({ id: f.id, version, path, disk }))).filter((x) => !done.has(`${x.id}:${x.version}`));
  console.log(`${todo.length} versions to score (${done.size} done)`);
  for (const [i, x] of todo.entries()) {
    const mean = tokens / Math.max(1, done.size + i);
    if ((tokens + mean) * USD_PER_TOKEN > CAP_USD) {
      console.log(`stopping: running cost US$${(tokens * USD_PER_TOKEN).toFixed(2)} would pass US$${CAP_USD}`);
      process.exit(2);
    }
    const r = await score(base, token, x.path, readFileSync(x.disk, "utf8"));
    tokens += r.inputTokens ?? 0;
    appendFileSync(OUT, JSON.stringify({ key: `${x.id}:${x.version}`, id: x.id, version: x.version, path: x.path, ...r, at: new Date().toISOString() }) + "\n");
    if (i % 25 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${todo.length} ${x.id} ${x.version} ${r.status} ${r.score ?? ""}`);
  }
  console.log(`done; input tokens ${tokens}, about US$${(tokens * USD_PER_TOKEN).toFixed(2)}`);
}
