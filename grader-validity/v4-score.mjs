// V4 step 4: score every eligible file of every kept PR at the PR's reference commit (the commit
// reviewers first commented on), production engine, noCache, one request at a time. Files not
// present at that commit are recorded as missing. Resumable.
//   INTERNAL_TOKEN=$(cat ~/.mergegrade-internal-token) node v4-score.mjs [base-url]   → v4-scores.jsonl
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { parseCsv } from "../validity-study/csv.mjs";
import { summary } from "./v3-score.mjs";

const OUT = "v4-scores.jsonl";
export const fileKey = (r) => `${r.repo}#${r.pr}:${r.path}`;

async function raw(repo, rev, path) {
  for (let attempt = 1; ; attempt++) {
    const res = await fetch(`https://raw.githubusercontent.com/${repo}/${rev}/${path}`);
    if (res.ok) return res.text();
    if (res.status === 404) return null;
    if (attempt >= 3) throw new Error(`${res.status} fetching ${repo}@${rev}:${path}`);
    await new Promise((r) => setTimeout(r, 3000 * attempt));
  }
}

async function score(base, token, path, source) {
  for (let attempt = 1; ; attempt++) {
    const res = await fetch(`${base}/internal/score-file`, { method: "POST", headers: { authorization: `Bearer ${token}`, "content-type": "application/json" }, body: JSON.stringify({ path, source, noCache: true }) });
    if (res.ok) return summary((await res.json()).result);
    if (res.status === 413) return { status: "too_large" }; // request body over the engine's limit: recorded and counted, not retried
    if (attempt >= 3) throw new Error(`${res.status} scoring ${path}`);
    await new Promise((r) => setTimeout(r, 5000 * attempt));
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const base = process.argv[2] ?? "https://app.mergegrade.dev";
  const token = process.env.INTERNAL_TOKEN;
  if (!token) throw new Error("set INTERNAL_TOKEN");
  const refs = new Map(parseCsv(readFileSync("v4-prs.csv", "utf8")).map((p) => [`${p.repo}#${p.pr}`, p.ref]));
  const files = parseCsv(readFileSync("v4-files.csv", "utf8"));
  const done = new Set(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l).key) : []);
  const todo = files.filter((f) => !done.has(fileKey(f)));
  console.log(`${todo.length} files to score (${done.size} done)`);
  for (const [i, f] of todo.entries()) {
    const ref = refs.get(`${f.repo}#${f.pr}`);
    const source = await raw(f.repo, ref, f.path);
    const r = source === null ? { status: "missing" } : await score(base, token, f.path, source);
    appendFileSync(OUT, JSON.stringify({ key: fileKey(f), ref, ...r, at: new Date().toISOString() }) + "\n");
    if (i % 50 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${todo.length} ${f.repo} ${r.status} ${r.score ?? ""}`);
  }
  console.log("done");
}
