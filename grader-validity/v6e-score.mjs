// V6e (V6E-PREREGISTRATION.md): score every source file each GoodCodeBench patch touches, with the
// production engine (mergegrade-app main 1f7ecba) run locally under `wrangler dev`; production is
// not called. Reads v6e-files.csv (v6e_prepare.py) and the data folder; writes scores only.
//   node v6e-score.mjs <data> plan                 request counts and move groups → v6e-groups.csv (no requests)
//   INTERNAL_TOKEN=… node v6e-score.mjs <data> check [base]   engine check: 30 V6 reviewed files
//   INTERNAL_TOKEN=… node v6e-score.mjs <data> score [base]   after files, then before files, then groups
//   → v6e-scores.jsonl (one row per request or reuse: key, kind, status, score, criteria, inputTokens, ms)
// Resumable; stops before the running cost would pass US$10 (the engine check included).
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseCsv, writeCsv } from "../validity-study/csv.mjs";
import { detectMoves, filePair, SPLIT_SHARE } from "./move-detect.mjs";
import { groupFile } from "./move-group.mjs";
import { summary } from "./v3-score.mjs";
import { seeded } from "./v6d-score.mjs";
import { languageName } from "./v6-score.mjs";

const OUT = "v6e-scores.jsonl";
export const PRICE_PER_TOKEN = 0.24e-6; // US$ per input token, @cf/cloudflare/clef list price used in V6
export const CAP_USD = 10;
const CHECK_FILES = 30;
const CHECK_SEED = 20261212;

export const sha256 = (text) => createHash("sha256").update(text).digest("hex");
export const afterKey = (path, sha) => `after:${path}:${sha}`;
export const beforeKey = (path, sha) => `before:${path}:${sha}`;
export const groupKey = (path, sha) => `group:${path}:${sha}`;

/** Tokens a request is likely to use, for the cap check before it is sent (prompt overhead plus text). */
export const estimateTokens = (text) => 1500 + Math.ceil(text.length / 3);

/** Running cost of the rows written so far. */
export const spent = (rows) => rows.reduce((s, r) => s + (r.inputTokens ?? 0) * PRICE_PER_TOKEN, 0);

/** V6 rows that the same (path, content) can reuse: the reviewed file's before and after versions. */
export function v6Reuse(v6Runs, v6Rows) {
  const scored = new Map(v6Rows.filter((r) => r.status === "scored").map((r) => [r.key, r]));
  const out = new Map();
  for (const r of v6Runs) {
    const a = scored.get(`after:${r.model_id}:${r.task_id}`);
    if (a && r.after_sha256) out.set(afterKey(r.reviewed_file, r.after_sha256), `after:${r.model_id}:${r.task_id}`);
    const b = scored.get(`before:${r.task_id}`);
    if (b && r.before_sha256) out.set(beforeKey(r.reviewed_file, r.before_sha256), `before:${r.task_id}`);
  }
  return out;
}

const runId = (f) => `${f.model_id}\u0001${f.task_id}`;

/** Unique after and before requests, in the preregistered order (after first). */
export function fileJobs(files, data) {
  const jobs = new Map();
  for (const f of files.filter((x) => x.outcome === "ok")) {
    const name = f.language_name || undefined;
    const ak = afterKey(f.path, f.after_sha256);
    if (!jobs.has(ak)) jobs.set(ak, { key: ak, kind: "after", path: f.path, name, file: join(data, "v6e", "after", f.model_id, f.task_id, f.path) });
  }
  const before = new Map();
  for (const f of files.filter((x) => x.outcome === "ok" && x.status !== "added")) {
    const path = f.old_path || f.path;
    const bk = beforeKey(path, f.before_sha256);
    if (!before.has(bk)) before.set(bk, { key: bk, kind: "before", path, name: f.language_name || undefined, file: join(data, "v6e", "before", f.task_id, path) });
  }
  return [...jobs.values(), ...before.values()];
}

/**
 * Split-out groups of one run (TS/JS product-path files only): a move whose source still exists and
 * whose target is a new file holding at least SPLIT_SHARE of its tokens from the source. A file
 * joins at most one group (the source it took the most tokens from); a source that is itself split
 * into another group's member is left alone. Members must all be scored files of the run.
 */
export function splitGroups(moves, okPaths) {
  const best = new Map(); // target → move
  for (const m of moves) {
    if (m.fromDeleted || !m.toNew || m.toShare < SPLIT_SHARE) continue;
    if (!okPaths.has(m.from) || !okPaths.has(m.to)) continue;
    const cur = best.get(m.to);
    if (!cur || m.tokens > cur.tokens) best.set(m.to, m);
  }
  const groups = new Map();
  for (const [to, m] of best) {
    if (best.has(m.from)) continue; // the source is itself a split-out: not grouped
    if (!groups.has(m.from)) groups.set(m.from, []);
    groups.get(m.from).push(to);
  }
  return [...groups].map(([source, members]) => ({ source, members: members.sort() }));
}

/** Group files of the TS/JS runs: the group rows (ids and paths, for v6e-groups.csv) and the requests. */
export function groupJobs(files, data) {
  const byRun = new Map();
  for (const f of files) {
    if (f.route !== "product") continue;
    if (!byRun.has(runId(f))) byRun.set(runId(f), []);
    byRun.get(runId(f)).push(f);
  }
  const rows = [];
  const jobs = new Map();
  for (const run of byRun.values()) {
    const ok = run.filter((f) => f.outcome === "ok");
    const pairs = ok.map((f) =>
      filePair(f.status === "added" ? null : join(data, "v6e", "before", f.task_id, f.old_path || f.path), join(data, "v6e", "after", f.model_id, f.task_id, f.path), f.path),
    );
    const { moves } = detectMoves(pairs.map((p, i) => ({ ...p, isNew: ok[i].status === "added" })));
    const text = (p) => readFileSync(join(data, "v6e", "after", run[0].model_id, run[0].task_id, p), "utf8");
    for (const g of splitGroups(moves, new Set(ok.map((f) => f.path)))) {
      const joined = groupFile({ path: g.source, text: text(g.source) }, g.members.map((p) => ({ path: p, text: text(p) })));
      const sha = sha256(joined);
      const key = groupKey(g.source, sha);
      rows.push({ model_id: run[0].model_id, task_id: run[0].task_id, source: g.source, members: g.members.join(" "), group_sha256: sha, group_lines: joined.split("\n").length - 1 });
      if (!jobs.has(key)) jobs.set(key, { key, kind: "group", path: g.source, name: undefined, text: joined });
    }
  }
  return { rows, jobs: [...jobs.values()], runs: byRun.size };
}

async function post(base, token, path, source, name) {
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

const readRows = () => (existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);

function write(rows, row) {
  appendFileSync(OUT, JSON.stringify(row) + "\n");
  rows.push(row);
}

async function check(base, token, data, rows) {
  const v6 = readFileSync("v6-scores.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l));
  const scored = new Map(v6.filter((r) => r.status === "scored").map((r) => [r.key, r.score]));
  const runs = parseCsv(readFileSync("v6-runs.csv", "utf8")).filter((r) => scored.has(`after:${r.model_id}:${r.task_id}`));
  const jobs = runs.map((r) => ({ key: `after:${r.model_id}:${r.task_id}`, r }));
  const picked = seeded(jobs, CHECK_SEED).slice(0, CHECK_FILES);
  let off = 0;
  for (const j of picked) {
    const key = `check:${j.key}`;
    let row = rows.find((x) => x.key === key);
    if (!row) {
      const source = readFileSync(join(data, "after", j.r.model_id, j.r.task_id, j.r.reviewed_file), "utf8");
      if (spent(rows) + estimateTokens(source) * PRICE_PER_TOKEN > CAP_USD) throw new Error("cost cap reached in the engine check");
      const res = await post(base, token, j.r.reviewed_file, source, languageName(j.r.language, j.r.reviewed_file));
      row = { key, kind: "check", v6: scored.get(j.key), ...res, at: new Date().toISOString() };
      write(rows, row);
    }
    if (row.score === null || row.score === undefined || Math.abs(row.score - row.v6) > 0.1) off++;
  }
  console.log(`engine check: ${CHECK_FILES - off}/${CHECK_FILES} reproduce V6 within 0.1; cost so far $${spent(rows).toFixed(3)}`);
  if (off >= 3) throw new Error("engine check failed: 3 or more of 30 files differ from V6 by over 0.1; stop");
}

async function scoreAll(base, token, jobs, reuse, rows) {
  const done = new Set(rows.map((r) => r.key));
  if (!rows.some((r) => r.kind === "check")) throw new Error("run the engine check first");
  const todo = jobs.filter((j) => !done.has(j.key));
  console.log(`${todo.length} jobs left`);
  for (const [i, j] of todo.entries()) {
    if (reuse.has(j.key)) {
      write(rows, { key: j.key, kind: j.kind, reused: reuse.get(j.key) });
      continue;
    }
    const source = j.text ?? readFileSync(j.file, "utf8");
    if (spent(rows) + estimateTokens(source) * PRICE_PER_TOKEN > CAP_USD) {
      console.log(`stopped at the US$${CAP_USD} cap after $${spent(rows).toFixed(2)}; ${todo.length - i} jobs left`);
      return;
    }
    const res = await post(base, token, j.path, source, j.name);
    write(rows, { key: j.key, kind: j.kind, ...res, at: new Date().toISOString() });
    if (i % 100 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${todo.length} ${j.kind} ${res.status} $${spent(rows).toFixed(2)}`);
  }
  console.log(`done; $${spent(rows).toFixed(2)}`);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [data, mode, base = "http://127.0.0.1:8787"] = process.argv.slice(2);
  if (!data || !["plan", "check", "score"].includes(mode)) throw new Error("usage: node v6e-score.mjs <data> plan|check|score [base]");
  const files = parseCsv(readFileSync("v6e-files.csv", "utf8"));
  const v6Rows = readFileSync("v6-scores.jsonl", "utf8").trim().split("\n").map((l) => JSON.parse(l));
  const reuse = v6Reuse(parseCsv(readFileSync("v6-runs.csv", "utf8")), v6Rows);
  const token = process.env.INTERNAL_TOKEN;
  if (mode === "plan") {
    const jobs = fileJobs(files, data);
    const groups = groupJobs(files, data);
    if (groups.rows.length) writeCsv("v6e-groups.csv", groups.rows);
    const by = (k) => jobs.filter((j) => j.kind === k);
    const fresh = (list) => list.filter((j) => !reuse.has(j.key)).length;
    console.log(`after: ${by("after").length} unique (${fresh(by("after"))} to request), before: ${by("before").length} (${fresh(by("before"))} to request)`);
    console.log(`TS/JS runs ${groups.runs}, runs with a group ${new Set(groups.rows.map((r) => r.model_id + r.task_id)).size}, groups ${groups.rows.length}, group requests ${groups.jobs.length}`);
  } else {
    if (!token) throw new Error("INTERNAL_TOKEN is not set");
    const rows = readRows();
    if (mode === "check") await check(base, token, data, rows);
    else await scoreAll(base, token, [...fileJobs(files, data), ...groupJobs(files, data).jobs], reuse, rows);
  }
}
