// E2 (E2-PREREGISTRATION.md): ask the judge to compare each GoodCodeBench run's reviewed file before
// and after the patch, in both orders, on the mergegrade-app experiment branch (local `wrangler dev`,
// POST /internal/compare-file; production is not touched). Resumable; one request at a time.
//   ENGINE=<app commit> INTERNAL_TOKEN=<local dev token> node e2-score.mjs <phase> ~/Programming/goodcodebench-data [base-url]
//   phase: check (30 identical pairs) | dev (15 dev tasks) | test (every other task)
//   → e2-scores.jsonl (one row per request: key, phase, order, engine, status, criteria, weighted, inputTokens, ms)
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseCsv } from "../validity-study/csv.mjs";
import { languageName } from "./v6-score.mjs";
import { seeded } from "./v6d-score.mjs";

const OUT = "e2-scores.jsonl";
export const SPLIT_SEED = 20261213;
export const DEV_TASKS = 15;
const CHECK_FILES = 30;
const ORDERS = ["before_first", "after_first"];
/** Before plus after must fit what one file may use (the engine refuses more). */
const MAX_CHARS = 180_000;

/** V6's scored after files, by run key `after:<model>:<task>`. */
export function v6Scored(jsonl) {
  const keys = new Set();
  for (const line of jsonl.trim().split("\n")) {
    const row = JSON.parse(line);
    if (row.status === "scored" && row.key.startsWith("after:")) keys.add(row.key);
  }
  return keys;
}

/** Tasks with at least one resolved and one unresolved scored run, split into dev and test. */
export function splitTasks(runs, scored, seed = SPLIT_SEED, devCount = DEV_TASKS) {
  const labels = new Map();
  for (const r of runs) {
    if (!scored.has(`after:${r.model_id}:${r.task_id}`)) continue;
    const set = labels.get(r.task_id) ?? new Set();
    set.add(r.resolved);
    labels.set(r.task_id, set);
  }
  const informative = [...labels].filter(([, s]) => s.size === 2).map(([t]) => t).sort();
  const shuffled = seeded(informative, seed);
  const dev = new Set(shuffled.slice(0, devCount));
  return { dev, test: new Set(shuffled.slice(devCount)) };
}

/** Class of a weighted change for the order-consistency rule. */
export function changeClass(weighted, band = 0.1) {
  return weighted < -band ? -1 : weighted > band ? 1 : 0;
}

async function compare(base, token, body) {
  for (let attempt = 1; ; attempt++) {
    const started = Date.now();
    const res = await fetch(`${base}/internal/compare-file`, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: JSON.stringify(body),
    });
    if (res.ok) {
      const out = await res.json();
      const criteria = out.criteria ? Object.fromEntries(Object.entries(out.criteria).map(([k, v]) => [k, v.delta])) : null;
      return { status: out.status, reason: out.reason ?? null, criteria, weighted: out.weighted ?? null, inputTokens: out.inputTokens ?? null, ms: Date.now() - started };
    }
    if (res.status === 413) return { status: "too_large" };
    if (attempt >= 3) throw new Error(`${res.status} comparing ${body.path}`);
    await new Promise((r) => setTimeout(r, 5000 * attempt));
  }
}

function jobs(data, runs, scored, tasks) {
  return runs
    .filter((r) => scored.has(`after:${r.model_id}:${r.task_id}`) && tasks.has(r.task_id))
    .map((r) => ({ r, key: `${r.model_id}:${r.task_id}`, before: join(data, "before", r.task_id, r.reviewed_file), after: join(data, "after", r.model_id, r.task_id, r.reviewed_file) }));
}

async function run(phase, data, base, token, engine) {
  const runs = parseCsv(readFileSync("v6-runs.csv", "utf8"));
  const scored = v6Scored(readFileSync("v6-scores.jsonl", "utf8"));
  const { dev, test } = splitTasks(runs, scored);
  const done = new Set(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)).filter((r) => r.engine === engine).map((r) => `${r.phase}:${r.order}:${r.key}`) : []);
  // Amendment 1: the setup check draws only files that fit as both versions (2 × after ≤ MAX_CHARS).
  const fitsTwice = (j) => 2 * readFileSync(j.after, "utf8").length <= MAX_CHARS;
  const list = phase === "check" ? seeded(jobs(data, runs, scored, dev), SPLIT_SEED).filter(fitsTwice).slice(0, CHECK_FILES) : jobs(data, runs, scored, phase === "dev" ? dev : test);
  const orders = phase === "check" ? ["before_first"] : ORDERS;
  const todo = list.flatMap((j) => orders.map((order) => ({ ...j, order }))).filter((j) => !done.has(`${phase}:${j.order}:${j.key}`));
  console.log(`${phase}: ${list.length} runs, ${todo.length} requests to make (dev ${dev.size} tasks, test ${test.size})`);
  for (const [i, j] of todo.entries()) {
    const afterText = readFileSync(j.after, "utf8");
    const beforeText = phase === "check" ? afterText : readFileSync(j.before, "utf8");
    const name = languageName(j.r.language, j.r.reviewed_file);
    let res;
    if (phase !== "check" && beforeText === afterText) res = { status: "identical", weighted: 0, criteria: null };
    else if (beforeText.length + afterText.length > MAX_CHARS) res = { status: "too_large" };
    else res = await compare(base, token, { path: j.r.reviewed_file, before: beforeText, after: afterText, order: j.order, ...(name ? { languageName: name } : {}) });
    appendFileSync(OUT, JSON.stringify({ key: j.key, phase, order: j.order, engine, ...res, at: new Date().toISOString() }) + "\n");
    if (i % 50 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${todo.length} ${j.order} ${res.status}`);
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [phase, data, base = "http://127.0.0.1:8787"] = process.argv.slice(2);
  const token = process.env.INTERNAL_TOKEN;
  const engine = process.env.ENGINE;
  if (!["check", "dev", "test"].includes(phase) || !data || !token || !engine) throw new Error("usage: ENGINE=<app commit> INTERNAL_TOKEN=… node e2-score.mjs check|dev|test <data-dir> [base-url]");
  await run(phase, data, base, token, engine);
  console.log("done");
}
