// V2 step 3: score both versions (parent and commit) of every file change in v2-pairs.csv and
// v2-pairs-conventional.csv with the production engine (noCache, one request at a time).
// Sources come from raw.githubusercontent.com. Resumable: v2-scores.jsonl is appended and rows
// already there are skipped.
//   INTERNAL_TOKEN=$(cat ~/.mergegrade-internal-token) node v2-score.mjs [https://app.mergegrade.dev]
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { parseCsv } from "../validity-study/csv.mjs";

// V2b reuses this script with V2_PAIRS (comma-separated pair files) and V2_SCORES set.
const OUT = process.env.V2_SCORES ?? "v2-scores.jsonl";
export const changeKey = (r) => `${r.repo}@${r.sha}:${r.path}`;

/** Unique file changes across the pair files, in file order. */
export function changes(...lists) {
  const seen = new Map();
  for (const r of lists.flat()) if (!seen.has(changeKey(r))) seen.set(changeKey(r), r);
  return [...seen.values()];
}

async function raw(repo, rev, path, fetcher = fetch) {
  for (let attempt = 1; ; attempt++) {
    const res = await fetcher(`https://raw.githubusercontent.com/${repo}/${rev}/${path}`);
    if (res.ok) return res.text();
    if (attempt >= 3) throw new Error(`${res.status} fetching ${repo}@${rev}:${path}`);
    await new Promise((r) => setTimeout(r, 3000 * attempt));
  }
}

async function score(base, token, path, source) {
  for (let attempt = 1; ; attempt++) {
    const res = await fetch(`${base}/internal/score-file`, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: JSON.stringify({ path, source, noCache: true }),
    });
    if (res.ok) {
      const { result } = await res.json();
      return { status: result.status, score: result.score ?? null, criteria: result.criteria ?? null, lines: result.lines };
    }
    if (attempt >= 3) throw new Error(`${res.status} scoring ${path}`);
    await new Promise((r) => setTimeout(r, 5000 * attempt));
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const base = process.argv[2] ?? "https://app.mergegrade.dev";
  const token = process.env.INTERNAL_TOKEN;
  if (!token) throw new Error("set INTERNAL_TOKEN");
  const files = process.env.V2_PAIRS?.split(",") ?? ["v2-pairs.csv", "v2-pairs-conventional.csv"];
  const lists = files.map((f) => parseCsv(readFileSync(f, "utf8")));
  const done = new Set(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l).key) : []);
  const todo = changes(...lists).filter((r) => !done.has(changeKey(r)));
  console.log(`${todo.length} file changes to score (${done.size} done)`);
  for (const [i, r] of todo.entries()) {
    const before = await score(base, token, r.path, await raw(r.repo, r.parent, r.path));
    const after = await score(base, token, r.path, await raw(r.repo, r.sha, r.path));
    appendFileSync(OUT, JSON.stringify({ key: changeKey(r), before, after, at: new Date().toISOString() }) + "\n");
    if (i % 20 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${todo.length} ${r.repo} ${before.score}→${after.score}`);
  }
  console.log("done");
}
