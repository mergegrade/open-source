// V2c step 5 (V2C-PREREGISTRATION.md): score both sides of every file change in v2c-pairs.csv with the
// production engine run locally (`wrangler dev`, mergegrade-app main 81171d0; production is never
// called), noCache, one request at a time. Sources come from raw.githubusercontent.com.
//   INTERNAL_TOKEN=… node v2c-score.mjs check [base]   30 V2b file versions (seed 20261221), within 0.1
//   INTERNAL_TOKEN=… node v2c-score.mjs score [base]   → v2c-scores.jsonl
// Resumable. Stops before the running cost, the check included, would pass US$5.
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { parseCsv } from "../validity-study/csv.mjs";
import { changes, changeKey } from "./v2-score.mjs";
import { seeded } from "./v6d-score.mjs";
import { score } from "./v6-score.mjs";

const OUT = "v2c-scores.jsonl";
const CHECK = "v2c-check-scores.jsonl";
export const PRICE_PER_TOKEN = 0.24e-6;
export const CAP_USD = 5;
const SEED = 20261221;
const CHECK_FILES = 30;
export const TOLERANCE = 0.1;

const rows = (f) => (existsSync(f) ? readFileSync(f, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);
export const spentUsd = (lines) => lines.reduce((s, r) => s + ((r.before?.inputTokens ?? 0) + (r.after?.inputTokens ?? 0) + (r.inputTokens ?? 0)) * PRICE_PER_TOKEN, 0);
const estimate = (text) => (1500 + Math.ceil(text.length / 3)) * PRICE_PER_TOKEN;

async function raw(repo, rev, path) {
  for (let attempt = 1; ; attempt++) {
    const res = await fetch(`https://raw.githubusercontent.com/${repo}/${rev}/${path.split("/").map(encodeURIComponent).join("/")}`);
    if (res.ok) return res.text();
    if (attempt >= 3) throw new Error(`${res.status} fetching ${repo}@${rev}:${path}`);
    await new Promise((r) => setTimeout(r, 3000 * attempt));
  }
}

/** The V2b versions the engine check rescores: (key, side) in a seeded order. */
export function checkJobs(v2bScores) {
  const all = v2bScores.flatMap((s) => ["before", "after"].filter((side) => s[side].status === "scored").map((side) => ({ key: s.key, side, expected: s[side].score })));
  return seeded(all, SEED).slice(0, CHECK_FILES);
}

/** "repo@sha:path" back into its parts. */
export function parseKey(key) {
  const at = key.indexOf("@");
  const colon = key.indexOf(":", at);
  return { repo: key.slice(0, at), sha: key.slice(at + 1, colon), path: key.slice(colon + 1) };
}

async function check(base, token) {
  const pairsRows = ["v2b-pairs.csv", "v2b-pairs-all.csv"].flatMap((f) => parseCsv(readFileSync(f, "utf8")));
  const parentOf = new Map(pairsRows.map((r) => [changeKey(r), r.parent]));
  const done = new Set(rows(CHECK).map((r) => `${r.key}|${r.side}`));
  for (const j of checkJobs(rows("v2b-scores.jsonl"))) {
    if (done.has(`${j.key}|${j.side}`)) continue;
    const k = parseKey(j.key);
    const rev = j.side === "after" ? k.sha : parentOf.get(j.key);
    const got = await score(base, token, k.path, await raw(k.repo, rev, k.path));
    appendFileSync(CHECK, `${JSON.stringify({ key: j.key, side: j.side, expected: j.expected, status: got.status, score: got.score, inputTokens: got.inputTokens, at: new Date().toISOString() })}\n`);
  }
  const res = rows(CHECK);
  const off = res.filter((r) => r.status !== "scored" || Math.abs(r.score - r.expected) > TOLERANCE + 1e-9);
  console.log(`engine check: ${res.length - off.length}/${res.length} within ${TOLERANCE}; ${off.length} off${off.length ? `: ${off.map((r) => `${r.expected}→${r.score}`).join(", ")}` : ""}`);
  if (off.length >= 3) throw new Error("engine check failed: 3 or more versions off");
}

async function scoreAll(base, token) {
  const out = rows(OUT);
  const done = new Set(out.map((r) => r.key));
  const todo = changes(parseCsv(readFileSync("v2c-pairs.csv", "utf8"))).filter((r) => !done.has(changeKey(r)));
  let spent = spentUsd(rows(CHECK)) + spentUsd(out);
  console.log(`${todo.length} file changes to score (${done.size} done), US$${spent.toFixed(3)} spent`);
  for (const [i, r] of todo.entries()) {
    const [b, a] = [await raw(r.repo, r.parent, r.path), await raw(r.repo, r.sha, r.path)];
    if (spent + estimate(b) + estimate(a) > CAP_USD) throw new Error(`stopping: the next file change would pass US$${CAP_USD} (spent ${spent.toFixed(3)})`);
    const before = await score(base, token, r.path, b);
    const after = await score(base, token, r.path, a);
    const row = { key: changeKey(r), before, after, at: new Date().toISOString() };
    appendFileSync(OUT, `${JSON.stringify(row)}\n`);
    spent += spentUsd([row]);
    if (i % 50 === 0) console.log(`${row.at} ${i + 1}/${todo.length} ${before.score}→${after.score} US$${spent.toFixed(3)}`);
  }
  console.log(`done, US$${spent.toFixed(3)}`);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [mode, base = "http://127.0.0.1:8787"] = process.argv.slice(2);
  const token = process.env.INTERNAL_TOKEN;
  if (!token) throw new Error("INTERNAL_TOKEN is not set");
  if (!/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(base)) throw new Error("V2c scores with the local engine only");
  if (mode === "check") await check(base, token);
  else if (mode === "score") await scoreAll(base, token);
  else throw new Error("usage: node v2c-score.mjs check|score [base]");
}
