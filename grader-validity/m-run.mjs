// M runs (M-PREREGISTRATION.md), one step at a time on the Mac mini. Sources stay in the data folders;
// only numbers, ids, repository paths and statuses are written here. Every step is resumable.
//   node m-run.mjs variants <e1-data>          CS (cleanup, then split), S1N (reformat, then split), S1P (split, part renamed)
//   node m-run.mjs detect <e1-data>            the detector on E1/T2 versions → m-detect.csv
//   node m-run.mjs prs                         the detector on the 600 C3 PRs → m-prs.csv, m-moves.csv
//   node m-run.mjs review-list                 the moves to review → m-review-todo.csv (reviewer writes m-review.csv)
//   node m-run.mjs gcb <gcb-data>              the detector on GoodCodeBench patches → m-gcb.csv (exploratory)
//   ENGINE=… INTERNAL_TOKEN=… node m-run.mjs check|score <e1-data> [base-url]     → m-scores.jsonl
//   ENGINE=… INTERNAL_TOKEN=… node m-run.mjs real [base-url]                       → m-scores.jsonl (secondary)
// Amendment 1: M_TAG=a1 suffixes the detect, prs and review files (m-detect-a1.csv, …); M_SAMPLES lists the
// PR samples to read (default: rounds 1 and 2), e.g. M_SAMPLES=c3-sample-r3.csv.
import { execFileSync } from "node:child_process";
import { appendFileSync, existsSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseCsv } from "./c-run.mjs";
import { partPath } from "./e1-transform.mjs";
import { detectMoves, filePair, isSource, parseUnifiedDiff, repoDiff } from "./move-detect.mjs";
import { groupFile } from "./move-group.mjs";
import { score } from "./v6-score.mjs";

export const SEED = 20261219;
const TAG = process.env.M_TAG ? `-${process.env.M_TAG}` : "";
const SAMPLES = (process.env.M_SAMPLES ?? "c3-sample.csv,c3-sample-r2.csv").split(",");
const roundOf = (file) => file.match(/-(r\d+)\.csv$/)?.[1] ?? "r1";
export const REVIEW_MAX = 150;
export const REAL_MAX = 60;
export const MAX_SOURCE_FILES = 300;
export const CHECK_FILES = 10;
export const COST_CAP_USD = 3;
const USD_PER_TOKEN = 2.74 / 11.4e6; // V6's measured rate

const csvCell = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replaceAll('"', '""')}"` : String(v ?? ""));
function writeCsv(file, rows, keys) {
  writeFileSync(file, [keys.join(","), ...rows.map((r) => keys.map((k) => csvCell(r[k])).join(","))].join("\n") + "\n");
}
function appendCsv(file, row, keys) {
  if (!existsSync(file)) writeFileSync(file, keys.join(",") + "\n");
  appendFileSync(file, keys.map((k) => csvCell(row[k])).join(",") + "\n");
}
const readCsv = (f) => (existsSync(f) ? parseCsv(readFileSync(f, "utf8")) : []);
const git = (cwd, args) => execFileSync("git", args, { cwd, encoding: "utf8", maxBuffer: 512 * 1024 * 1024 }).trim();

/** Seeded shuffle (mulberry32), the same generator as E1's. */
export function shuffled(items, seed = SEED) {
  let a = seed >>> 0;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

const e1Files = () => parseCsv(readFileSync("e1-files.csv", "utf8"));
const okTransforms = () => new Set(parseCsv(readFileSync("e1-transforms.csv", "utf8")).filter((t) => t.status === "ok").map((t) => `${t.id}:${t.transform}`));
const cleanIds = () => new Set(parseCsv(readFileSync("t2-cleanups.csv", "utf8")).filter((r) => r.status === "ok").map((r) => r.id));

/** Run E1's transform tool on one file; returns its report (the outputs go to outDir/<T>/main|part/…). */
function transformTool(path, file, outDir) {
  const cmd = path.endsWith(".py")
    ? ["uv", ["run", "-q", "--python", "3.12", "python3", "e1_transform.py", file, outDir, path]]
    : ["node", ["e1-transform.mjs", file, outDir, path]];
  try {
    return JSON.parse(execFileSync(cmd[0], cmd[1], { encoding: "utf8" }).trim().split("\n").pop());
  } catch (err) {
    return { error: String(err.message).split("\n")[0].slice(0, 200) };
  }
}

// ---- variants ---------------------------------------------------------------------------------

function variants(data) {
  const out = "m-variants.csv";
  const keys = ["id", "variant", "status", "reason"];
  const done = new Set(readCsv(out).map((r) => `${r.id}:${r.variant}`));
  const ok = okTransforms();
  const clean = cleanIds();
  for (const f of e1Files()) {
    const jobs = [];
    // CS: the T2 cleanup, then E1's split.
    if (clean.has(f.id)) jobs.push(["CS", join(data, "t2", "clean", f.id, f.path), f.path, "S1"]);
    // S1N: E1's reformat, then E1's split.
    if (ok.has(`${f.id}:N1`)) jobs.push(["S1N", join(data, "variants", f.id, "N1", "main", f.path), f.path, "S1"]);
    // S1P: E1's split, then E1's rename (P1) applied to the part file only.
    if (ok.has(`${f.id}:S1`)) jobs.push(["S1P", join(data, "variants", f.id, "S1", "part", partPath(f.path)), partPath(f.path), "P1"]);
    for (const [variant, file, path, take] of jobs) {
      if (done.has(`${f.id}:${variant}`)) continue;
      const dir = join(data, "m", variant, f.id);
      rmSync(dir, { recursive: true, force: true });
      const rep = transformTool(path, file, dir);
      const r = rep.error ? { status: "failed", reason: rep.error } : rep[take] ?? { status: "failed", reason: "no report" };
      appendCsv(out, { id: f.id, variant, status: r.status, reason: r.reason ?? "" }, keys);
      console.log(f.id, variant, r.status);
    }
  }
}

// ---- detect (E1 / T2 versions) ------------------------------------------------------------------

/** Every case of one E1 file: [case, before file, [[after file, path], ...]]. The first after-file has the original's path. */
export function cases(data, f, ok, clean, mOk) {
  const src = join(data, "src", f.id, f.path);
  const v = (t, side, p) => join(data, "variants", f.id, t, side, p);
  const m = (variant, t, side, p) => join(data, "m", variant, f.id, t, side, p);
  const out = [];
  for (const t of ["N1", "N2", "P1"]) if (ok.has(`${f.id}:${t}`)) out.push([t, src, [[v(t, "main", f.path), f.path]]]);
  if (clean.has(f.id)) out.push(["clean", src, [[join(data, "t2", "clean", f.id, f.path), f.path]]]);
  if (ok.has(`${f.id}:S1`)) out.push(["S1", src, [[v("S1", "main", f.path), f.path], [v("S1", "part", partPath(f.path)), partPath(f.path)]]]);
  if (mOk.has(`${f.id}:CS`)) out.push(["CS", src, [[m("CS", "S1", "main", f.path), f.path], [m("CS", "S1", "part", partPath(f.path)), partPath(f.path)]]]);
  if (mOk.has(`${f.id}:S1N`)) out.push(["S1N", src, [[m("S1N", "S1", "main", f.path), f.path], [m("S1N", "S1", "part", partPath(f.path)), partPath(f.path)]]]);
  if (mOk.has(`${f.id}:S1P`)) out.push(["S1P", src, [[v("S1", "main", f.path), f.path], [m("S1P", "P1", "main", partPath(f.path)), partPath(f.path)]]]);
  return out;
}

function detect(data) {
  const ok = okTransforms();
  const clean = cleanIds();
  const mOk = new Set(readCsv("m-variants.csv").filter((r) => r.status === "ok").map((r) => `${r.id}:${r.variant}`));
  const rows = [];
  for (const f of e1Files()) {
    for (const [name, before, after] of cases(data, f, ok, clean, mOk)) {
      const files = after.map(([file, path], i) => (i === 0 ? filePair(before, file, path) : filePair(null, file, path)));
      const r = detectMoves(files);
      const top = r.moves[0];
      rows.push({ id: f.id, language: f.language, case: name, flagged: r.flagged, split_out: r.splitOut, moves: r.moves.length, top_tokens: top?.tokens ?? 0, top_to_share: top?.toShare ?? 0 });
    }
  }
  writeCsv(`m-detect${TAG}.csv`, rows, ["id", "language", "case", "flagged", "split_out", "moves", "top_tokens", "top_to_share"]);
  console.log(`${rows.length} cases`);
}

// ---- prs (C3 sample, both rounds) ------------------------------------------------------------------

function prs() {
  const out = `m-prs${TAG}.csv`;
  const keys = ["round", "group", "repo", "pr", "head", "base", "status", "source_files", "flagged", "split_out", "moves", "ms", "error"];
  const moveKeys = ["round", "repo", "pr", "from", "to", "tokens", "from_deleted", "to_new", "to_share"];
  const done = new Set(readCsv(out).map((r) => `${r.repo}#${r.pr}`));
  const sample = SAMPLES.flatMap((f) => parseCsv(readFileSync(f, "utf8")).map((r) => ({ ...r, round: roundOf(f) })));
  for (const s of sample) {
    if (done.has(`${s.repo}#${s.pr}`)) continue;
    const row = { round: s.round, group: s.group, repo: s.repo, pr: s.pr, head: s.head, base: s.base };
    const started = Date.now();
    const dir = realpathSync(mkdtempSync(join(tmpdir(), "m-")));
    try {
      git(dir, ["init", "-q"]);
      git(dir, ["remote", "add", "origin", `https://github.com/${s.repo}`]);
      // Blobless, depth 1: git diff then fetches only the blobs of changed files, in one batch.
      git(dir, ["fetch", "-q", "--filter=blob:none", "--depth=1", "origin", s.base, s.head]);
      const names = git(dir, ["diff", "--name-only", "-M", s.base, s.head]).split("\n").filter((p) => p && isSource(p));
      if (names.length > MAX_SOURCE_FILES) {
        appendCsv(out, { ...row, status: "too_large", source_files: names.length, ms: Date.now() - started }, keys);
        continue;
      }
      const r = detectMoves(repoDiff(dir, s.base, s.head));
      for (const m of r.moves) appendCsv(`m-moves${TAG}.csv`, { round: s.round, repo: s.repo, pr: s.pr, from: m.from, to: m.to, tokens: m.tokens, from_deleted: m.fromDeleted, to_new: m.toNew, to_share: m.toShare }, moveKeys);
      appendCsv(out, { ...row, status: "ok", source_files: names.length, flagged: r.flagged, split_out: r.splitOut, moves: r.moves.length, ms: Date.now() - started }, keys);
    } catch (err) {
      appendCsv(out, { ...row, status: "error", error: String(err.message).split("\n")[0].slice(0, 200), ms: Date.now() - started }, keys);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
    console.log(s.round, s.repo, s.pr);
  }
}

/** All flagged moves if at most REVIEW_MAX, else REVIEW_MAX of them in seeded order. */
export function reviewList(moves) {
  return moves.length <= REVIEW_MAX ? moves : shuffled(moves).slice(0, REVIEW_MAX);
}

// ---- gcb (exploratory) ----------------------------------------------------------------------------

function gcb(data) {
  const runs = parseCsv(readFileSync("v6-runs.csv", "utf8"));
  const rows = [];
  for (const r of runs) {
    const patch = join(data, "patches", r.model_id, `${r.task_id}.patch`);
    if (!existsSync(patch)) continue;
    // GoodCodeBench covers 13 languages: read every file of the patch, not only the product's.
    const files = parseUnifiedDiffAll(readFileSync(patch, "utf8"));
    const d = detectMoves(files);
    const fromReviewed = d.moves.filter((m) => m.from === r.reviewed_file).reduce((n, m) => n + m.tokens, 0);
    rows.push({ model_id: r.model_id, task_id: r.task_id, files: files.length, flagged: d.flagged, split_out: d.splitOut, moved_from_reviewed: fromReviewed });
  }
  writeCsv("m-gcb.csv", rows, ["model_id", "task_id", "files", "flagged", "split_out", "moved_from_reviewed"]);
  console.log(`${rows.length} patches`);
}

/** parseUnifiedDiff without the language filter (GoodCodeBench's languages). */
function parseUnifiedDiffAll(text) {
  // Rename every path to a .ts twin so the filter keeps it, then restore the path.
  const marked = text.replace(/^diff --git a\/(\S+) b\/(\S+)$/gm, "diff --git a/$1.__m.ts b/$2.__m.ts").replace(/^rename (from|to) (.+)$/gm, "rename $1 $2.__m.ts");
  return parseUnifiedDiff(marked).map((f) => ({ ...f, path: f.path.replace(/\.__m\.ts$/, ""), oldPath: f.oldPath?.replace(/\.__m\.ts$/, "") ?? null }));
}

// ---- scoring --------------------------------------------------------------------------------------

function scoredKeys(engine) {
  const f = "m-scores.jsonl";
  const rows = existsSync(f) ? readFileSync(f, "utf8").trim().split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];
  return { done: new Set(rows.filter((r) => r.engine === engine).map((r) => r.key)), tokens: rows.reduce((n, r) => n + (r.inputTokens ?? 0), 0) };
}

async function scoreJobs(jobs, base, token, engine) {
  let { done, tokens } = scoredKeys(engine);
  for (const j of jobs) {
    if (done.has(j.key)) continue;
    if (tokens * USD_PER_TOKEN > COST_CAP_USD) throw new Error(`cost cap US$${COST_CAP_USD} reached; stopping`);
    const r = await score(base, token, j.path, j.text);
    tokens += r.inputTokens ?? 0;
    appendFileSync("m-scores.jsonl", JSON.stringify({ key: j.key, id: j.id, version: j.version, engine, ...r, at: new Date().toISOString() }) + "\n");
    console.log(j.key, r.status, r.score ?? "");
  }
}

/** Primary scoring jobs: the S1 group file of every split, and the CS group file of every cleanup split. */
export function groupJobs(data) {
  const ok = okTransforms();
  const mOk = new Set(readCsv("m-variants.csv").filter((r) => r.status === "ok").map((r) => `${r.id}:${r.variant}`));
  const jobs = [];
  const read = (...p) => readFileSync(join(...p), "utf8");
  for (const f of e1Files()) {
    const pp = partPath(f.path);
    if (ok.has(`${f.id}:S1`)) {
      const text = groupFile({ path: f.path, text: read(data, "variants", f.id, "S1", "main", f.path) }, [{ path: pp, text: read(data, "variants", f.id, "S1", "part", pp) }]);
      jobs.push({ key: `${f.id}:S1_group`, id: f.id, version: "S1_group", path: f.path, text });
    }
    if (mOk.has(`${f.id}:CS`)) {
      const text = groupFile({ path: f.path, text: read(data, "m", "CS", f.id, "S1", "main", f.path) }, [{ path: pp, text: read(data, "m", "CS", f.id, "S1", "part", pp) }]);
      jobs.push({ key: `${f.id}:CS_group`, id: f.id, version: "CS_group", path: f.path, text });
    }
  }
  return jobs;
}

/** Secondary: real-PR split-outs (≤ REAL_MAX, seeded): A at base, A at head, each new B, and the group. */
async function real(base, token, engine) {
  const moves = readCsv("m-moves.csv").filter((m) => m.from_deleted === "false" && m.to_new === "true" && Number(m.to_share) >= 0.5);
  const prRows = new Map(readCsv("m-prs.csv").map((r) => [`${r.repo}#${r.pr}`, r]));
  const groups = new Map();
  for (const m of moves) {
    const k = `${m.repo}#${m.pr}:${m.from}`;
    if (!groups.has(k)) groups.set(k, { repo: m.repo, pr: m.pr, from: m.from, to: [] });
    groups.get(k).to.push(m.to);
  }
  for (const g of shuffled([...groups.values()]).slice(0, REAL_MAX)) {
    const pr = prRows.get(`${g.repo}#${g.pr}`);
    const dir = realpathSync(mkdtempSync(join(tmpdir(), "mr-")));
    try {
      git(dir, ["init", "-q"]);
      git(dir, ["remote", "add", "origin", `https://github.com/${g.repo}`]);
      git(dir, ["fetch", "-q", "--filter=blob:none", "--depth=1", "origin", pr.base, pr.head]);
      const show = (sha, p) => git(dir, ["show", `${sha}:${p}`]) + "\n";
      const id = `${g.repo}#${g.pr}:${g.from}`;
      const headA = show(pr.head, g.from);
      const bs = g.to.map((p) => ({ path: p, text: show(pr.head, p) }));
      await scoreJobs([
        { key: `${id}:base_A`, id, version: "base_A", path: g.from, text: show(pr.base, g.from) },
        { key: `${id}:head_A`, id, version: "head_A", path: g.from, text: headA },
        ...bs.map((b) => ({ key: `${id}:head_B:${b.path}`, id, version: "head_B", path: b.path, text: b.text })),
        { key: `${id}:group`, id, version: "group", path: g.from, text: groupFile({ path: g.from, text: headA }, bs) },
      ], base, token, engine);
    } catch (err) {
      appendFileSync("m-scores.jsonl", JSON.stringify({ key: `${g.repo}#${g.pr}:${g.from}:error`, engine, status: "error", error: String(err.message).slice(0, 200) }) + "\n");
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [step, a, b] = process.argv.slice(2);
  const token = process.env.INTERNAL_TOKEN;
  const engine = process.env.ENGINE;
  const base = (step === "real" ? a : b) ?? "http://127.0.0.1:8787";
  if (step === "variants" && a) variants(a);
  else if (step === "detect" && a) detect(a);
  else if (step === "prs") prs();
  else if (step === "review-list") {
    const moves = readCsv(`m-moves${TAG}.csv`);
    writeCsv(`m-review-todo${TAG}.csv`, reviewList(moves), ["round", "repo", "pr", "from", "to", "tokens", "to_new", "to_share"]);
    console.log(`${Math.min(moves.length, REVIEW_MAX)} of ${moves.length} moves to review`);
  } else if (step === "gcb" && a) gcb(a);
  else if (["check", "score", "real"].includes(step) && token && engine) {
    if (step === "check") {
      const files = e1Files().slice(0, CHECK_FILES);
      await scoreJobs(files.map((f) => ({ key: `${f.id}:original_check`, id: f.id, version: "original_check", path: f.path, text: readFileSync(join(a, "src", f.id, f.path), "utf8") })), base, token, engine);
    } else if (step === "score") await scoreJobs(groupJobs(a), base, token, engine);
    else await real(base, token, engine);
  } else {
    throw new Error("see the usage at the top of m-run.mjs");
  }
}

