// V6d (V6D-PREREGISTRATION.md): score the code each GoodCodeBench patch changed in its reviewed file,
// two ways, on the experiment branch of mergegrade-app (claude/project-thread-slp3yq, run locally
// with `wrangler dev`; production is not touched):
//   change  — the whole after file as context plus the file's unified diff in `changes`; the judge
//             scores only the code the change adds or modifies.
//   excerpt — only the changed regions of the after file (±10 lines), sent as the file.
// First a setup check: 30 seeded after files in the ordinary mode must reproduce their V6 score.
//   INTERNAL_TOKEN=<local dev token> node v6d-score.mjs ~/Programming/goodcodebench-data [base-url]
//   → v6d-scores.jsonl (one row per request: key, variant, status, score, criteria, inputTokens, ms)
import { execFileSync } from "node:child_process";
import { appendFileSync, existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseCsv } from "../validity-study/csv.mjs";
import { summary } from "./v3-score.mjs";
import { languageName } from "./v6-score.mjs";

const OUT = "v6d-scores.jsonl";
const CONTEXT = 10;
const CHECK_FILES = 30;
const CHECK_SEED = 20261212;
/** The diff and the excerpt each stay under the engine's 180,000-character file limit. */
const MAX_CHARS = 180_000;

/** The hunks of a `git diff` (headers dropped: they carry local temporary paths). */
export function hunksOnly(diff) {
  const at = diff.indexOf("\n@@");
  if (diff.startsWith("@@")) return diff;
  return at < 0 ? "" : diff.slice(at + 1);
}

/** After-file line numbers (1-based) that a diff adds, and the after positions where it only deletes. */
export function touchedLines(hunks) {
  const touched = new Set();
  let line = 0;
  for (const raw of hunks.split("\n")) {
    const head = /^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(raw);
    if (head) {
      line = Number(head[1]);
      continue;
    }
    if (raw.startsWith("+")) touched.add(line++);
    else if (raw.startsWith("-")) touched.add(Math.max(1, line));
    else if (raw.startsWith(" ") || raw === "") line++;
  }
  return [...touched].sort((a, b) => a - b);
}

/** The after file cut to the touched lines ± CONTEXT; gaps between kept regions become a line "...". */
export function excerpt(after, touched, context = CONTEXT) {
  const lines = after.split("\n");
  const keep = new Array(lines.length).fill(false);
  for (const t of touched) {
    for (let i = Math.max(0, t - 1 - context); i <= Math.min(lines.length - 1, t - 1 + context); i++) keep[i] = true;
  }
  const out = [];
  let gap = false;
  keep.forEach((k, i) => {
    if (k) {
      if (gap && out.length) out.push("...");
      out.push(lines[i]);
      gap = false;
    } else gap = true;
  });
  return out.join("\n");
}

/** A seeded shuffle (mulberry32) for the setup-check draw. */
export function seeded(items, seed) {
  let a = seed >>> 0;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const copy = [...items];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

function gitDiff(before, after) {
  try {
    return execFileSync("git", ["diff", "--no-index", "--no-color", "-U3", before, after], { encoding: "utf8", maxBuffer: 64 << 20 });
  } catch (err) {
    if (err.status === 1) return err.stdout; // files differ
    throw err;
  }
}

async function post(base, token, body) {
  for (let attempt = 1; ; attempt++) {
    const started = Date.now();
    const res = await fetch(`${base}/internal/score-file`, {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: JSON.stringify({ noCache: true, ...body }),
    });
    if (res.ok) {
      const result = (await res.json()).result;
      return { ...summary(result), reason: result.reason, inputTokens: result.inputTokens ?? null, ms: Date.now() - started };
    }
    if (res.status === 413) return { status: "too_large" };
    if (attempt >= 3) throw new Error(`${res.status} scoring ${body.path}`);
    await new Promise((r) => setTimeout(r, 5000 * attempt));
  }
}

function v6Scores() {
  const out = new Map();
  for (const line of readFileSync("v6-scores.jsonl", "utf8").trim().split("\n")) {
    const row = JSON.parse(line);
    if (row.status === "scored") out.set(row.key, row.score);
  }
  return out;
}

function jobsFor(data, runs, v6) {
  const jobs = [];
  for (const r of runs) {
    const key = `after:${r.model_id}:${r.task_id}`;
    if (!v6.has(key)) continue; // V6's scored set only
    const before = join(data, "before", r.task_id, r.reviewed_file);
    const after = join(data, "after", r.model_id, r.task_id, r.reviewed_file);
    jobs.push({ key, r, before, after });
  }
  return jobs;
}

async function setupCheck(base, token, jobs, v6, done) {
  const picked = seeded(jobs, CHECK_SEED).slice(0, CHECK_FILES);
  let off = 0;
  for (const j of picked) {
    const key = `check:${j.key}`;
    let row = done.get(key);
    if (!row) {
      const name = languageName(j.r.language, j.r.reviewed_file);
      const res = await post(base, token, { path: j.r.reviewed_file, source: readFileSync(j.after, "utf8"), ...(name ? { languageName: name } : {}) });
      row = { key, variant: "check", v6: v6.get(j.key), ...res, at: new Date().toISOString() };
      appendFileSync(OUT, JSON.stringify(row) + "\n");
    }
    if (row.score === null || Math.abs(row.score - row.v6) > 0.1) off++;
  }
  console.log(`setup check: ${CHECK_FILES - off}/${CHECK_FILES} reproduce V6`);
  if (off > 2) throw new Error("setup check failed: more than 2 of 30 files differ from V6 by over 0.1; stop and investigate");
}

async function scoreVariants(base, token, jobs, done) {
  const todo = jobs.flatMap((j) => ["change", "excerpt"].map((variant) => ({ ...j, variant }))).filter((j) => !done.has(`${j.variant}:${j.key}`));
  console.log(`${todo.length} requests to make`);
  for (const [i, j] of todo.entries()) {
    const name = languageName(j.r.language, j.r.reviewed_file);
    const afterText = readFileSync(j.after, "utf8");
    const hunks = hunksOnly(gitDiff(j.before, j.after));
    const base_ = { key: `${j.variant}:${j.key}`, variant: j.variant, at: new Date().toISOString() };
    let res;
    if (!hunks.trim()) res = { status: "no_change" };
    else if (j.variant === "change") res = hunks.length > MAX_CHARS ? { status: "too_large" } : await post(base, token, { path: j.r.reviewed_file, source: afterText, changes: hunks, ...(name ? { languageName: name } : {}) });
    else {
      const cut = excerpt(afterText, touchedLines(hunks));
      res = await post(base, token, { path: j.r.reviewed_file, source: cut, ...(name ? { languageName: name } : {}) });
      res.excerptLines = cut.split("\n").length;
    }
    appendFileSync(OUT, JSON.stringify({ ...base_, diffChars: hunks.length, ...res }) + "\n");
    if (i % 50 === 0) console.log(`${new Date().toISOString()} ${i + 1}/${todo.length} ${j.variant} ${res.status}`);
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const data = process.argv[2];
  const base = process.argv[3] ?? "http://127.0.0.1:8787";
  const token = process.env.INTERNAL_TOKEN;
  if (!data || !token) throw new Error("usage: INTERNAL_TOKEN=… node v6d-score.mjs <data-dir> [base-url]");
  const v6 = v6Scores();
  const jobs = jobsFor(data, parseCsv(readFileSync("v6-runs.csv", "utf8")), v6);
  const done = new Map(existsSync(OUT) ? readFileSync(OUT, "utf8").trim().split("\n").filter(Boolean).map((l) => [JSON.parse(l).key, JSON.parse(l)]) : []);
  await setupCheck(base, token, jobs, v6, done);
  await scoreVariants(base, token, jobs, done);
  console.log("done");
}
