// S3 stage 1, the grading runner (PREREGISTRATION-S3.md, "What is graded" and "Signals").
//
//   INTERNAL_TOKEN=… node s3-run.mjs setup          s3-setup.json: versions, function paths, default gate
//   INTERNAL_TOKEN=… node s3-run.mjs grade dev|test the collected PRs (heads.jsonl) in order (resumable)
//   node s3-run.mjs freeze                          the check scripts' sha256 into s3-setup.json
//   node s3-run.mjs frozen                          exit 0 when those hashes are committed, pushed and unchanged
//   node s3-run.mjs csv                             s3-prs.csv
//   node s3-run.mjs recheck dev                     the checks again on the dev PRs, no scoring (tuning only)
//
// S3b (PREREGISTRATION-S3B.md): with S3B=1 the runner reads s3b-sample.csv's PRs (heads.jsonl in
// S3_DATA), writes s3b-prs.csv with two more columns, gate_new and gate_changed, does not run the
// candidate checks (unfinished and mixed stay empty) and stops at US$10.
//
// Scores come from the local engine only, with the pinned app (81171d0) and analyzer (7b5ffd1),
// imported read-only. Clones are blobless, one repository at a time under ~/s3-data/work, removed
// when its PRs are done. Findings with symbol names stay in ~/s3-data.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync, rmSync, statfsSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const TOKEN = process.env.INTERNAL_TOKEN;
delete process.env.INTERNAL_TOKEN;
const HERE = import.meta.dirname;
export const DATA = process.env.S3_DATA ?? join(homedir(), "s3-data");
process.env.H15_DATA = DATA;
const io = await import("../grader-validity/h15-io.mjs");
const { APP, ANALYZER, ENGINE, PRICE_PER_TOKEN } = io;
process.env.PYTHONPATH = join(ANALYZER, "pylib");
const { isSource } = await import(join(ANALYZER, "src/paths.mjs"));
const { isTestFile } = await import(join(ANALYZER, "src/tests.mjs"));

const CHECKS = ["s3-checks.mjs", "s3_pyfacts.py"];
const SETUP = join(HERE, "s3-setup.json");
const LEDGER = join(DATA, "engine.jsonl");
const ROWS = join(DATA, "prs.jsonl");
const FINDINGS = join(DATA, "findings.jsonl");
const MAX_FILES = 25;
const PR_MS = 10 * 60_000;
const B = process.env.S3B === "1";
const COST_STOP = B ? 10 : 30;
const DISK_STOP = 4e9;
const COLUMNS = ["repo", "pr", "role", "merged", "agent", "head", "base", "head_rule", "review_commits", "lines", "files", "tests", "score", "gate", "min_delta", "size_warning", "unfinished", "mixed", "status", "cost", "seconds", ...(B ? ["gate_new", "gate_changed"] : [])];
const GIT_ENV = { ...process.env, GIT_LFS_SKIP_SMUDGE: "1", GIT_TERMINAL_PROMPT: "0", GIT_CONFIG_GLOBAL: "/dev/null", GIT_CONFIG_NOSYSTEM: "1" };

const readJsonl = (f) => (existsSync(f) ? readFileSync(f, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);
const append = (f, row) => appendFileSync(f, JSON.stringify(row) + "\n");
const sha256 = (f) => createHash("sha256").update(readFileSync(f)).digest("hex");
const log = (...a) => console.log(new Date().toTimeString().slice(0, 8), ...a);
export const git = (dir, ...args) => execFileSync("git", ["-c", "core.hooksPath=/dev/null", "-c", "core.symlinks=false", "-c", "core.quotePath=false", ...args], { cwd: dir, encoding: "utf8", env: GIT_ENV, maxBuffer: 1 << 30, timeout: PR_MS, stdio: ["ignore", "pipe", "pipe"] });

/** Gets blobs that are not here yet in one request; git itself would ask for them one by one. */
function fetchBlobs(dir, oids) {
  const here = new Set(git(dir, "cat-file", "--batch-all-objects", "--batch-check=%(objectname)", "--unordered").split("\n"));
  const missing = [...new Set(oids)].filter((o) => !here.has(o));
  if (missing.length) execFileSync("git", ["-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head", "--recurse-submodules=no", "--filter=blob:none", "--stdin"], { cwd: dir, env: GIT_ENV, input: missing.join("\n") + "\n", maxBuffer: 1 << 30, timeout: PR_MS, stdio: ["pipe", "pipe", "pipe"] });
}

/** The product's functions, called from the pinned tree. */
async function product() {
  const req = createRequire(join(APP, "package.json"));
  const { tsImport } = await import(pathToFileURL(req.resolve("tsx/esm/api")).href);
  const load = (p) => tsImport(join(APP, p), import.meta.url);
  const [score, gate, size, quality] = await Promise.all([load("src/feedback/score.ts"), load("src/feedback/gate.ts"), load("src/feedback/pr-size.ts"), load("src/setup/quality.ts")]);
  return { prScore: score.prScore, evaluateGate: gate.evaluateGate, measureSize: size.measureSize, isTooBig: size.isTooBig, DEFAULT_GATE: quality.DEFAULT_GATE };
}

const spent = () => readJsonl(LEDGER).reduce((s, l) => s + (l.inputTokens ?? 0) * PRICE_PER_TOKEN, 0);
class Stop extends Error {}
function guard() {
  const d = statfsSync("/System/Volumes/Data");
  if (d.bavail * d.bsize < DISK_STOP) throw new Stop("free disk under 4 GB");
  if (spent() >= COST_STOP) throw new Stop(`engine spend reached US$${COST_STOP}`);
}

/** One version of a file scored by the local engine (research score, noCache). */
async function scoreFile(path, source, purpose, signal) {
  for (let attempt = 1; ; attempt++) {
    try {
      const res = await fetch(`${ENGINE}/internal/score-file`, { method: "POST", signal, headers: { authorization: `Bearer ${TOKEN}`, "content-type": "application/json" }, body: JSON.stringify({ path, source, noCache: true }) });
      if (res.status !== 200) throw new Error(`engine ${res.status}`);
      const r = (await res.json()).result;
      append(LEDGER, { at: new Date().toISOString(), purpose, status: r.status, reason: r.reason, inputTokens: r.inputTokens ?? 0 });
      return r;
    } catch (err) {
      if (signal.aborted || attempt >= 4) throw err;
      await new Promise((ok) => setTimeout(ok, 3000 * attempt));
    }
  }
}

async function mapLimit(items, limit, fn) {
  const out = new Array(items.length);
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, async () => { while (next < items.length) { const i = next++; out[i] = await fn(items[i]); } }));
  return out;
}

/** The graded diff: status, paths and changed lines (null for a binary file). */
export function diffOf(dir, base, head) {
  const names = git(dir, "diff", "--name-status", "-z", "-M", "--no-ext-diff", base, head).split("\0");
  const changes = [];
  for (let i = 0; i + 1 < names.length;) {
    const status = names[i++][0];
    const old = names[i++];
    changes.push(status === "R" ? { status, old, path: names[i++] } : { status, path: old });
  }
  const counts = new Map();
  const stat = git(dir, "diff", "--numstat", "-z", "-M", "--no-ext-diff", base, head).split("\0");
  for (let i = 0; i < stat.length; i++) {
    const m = /^(\d+|-)\t(\d+|-)\t(.*)$/s.exec(stat[i]);
    if (!m) continue;
    const path = m[3] || (i += 2, stat[i]);
    counts.set(path, m[1] === "-" ? null : Number(m[1]) + Number(m[2]));
  }
  return changes.map((c) => ({ ...c, lines: counts.get(c.path) ?? null }));
}

/** A blobless repository with the two commits of each PR, and nothing checked out. */
export function openRepo(repo, dir) {
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  git(dir, "init", "-q");
  git(dir, "remote", "add", "origin", `https://github.com/${repo}`);
  git(dir, "config", "remote.origin.promisor", "true");
  git(dir, "config", "remote.origin.partialclonefilter", "blob:none");
}
export const fetchCommits = (dir, ...shas) => git(dir, "fetch", "-q", "--no-tags", "--depth=1", "--filter=blob:none", "origin", ...new Set(shas));

/** The commit's text files in <dir>/../tree, as the checks and the analyzer read them. */
export function checkout(dir, sha, notText) {
  const tree = `${dir}-tree`;
  rmSync(tree, { recursive: true, force: true });
  mkdirSync(tree, { recursive: true });
  const entries = git(dir, "ls-tree", "-r", "-z", sha).split("\0").filter(Boolean).map((l) => /^(\d+) \w+ (\S+)\t(.*)$/s.exec(l)).filter((e) => e[1].startsWith("100"));
  const tracked = entries.map((e) => e[3]);
  fetchBlobs(dir, entries.filter((e) => !notText.test(e[3])).map((e) => e[2]));
  const list = `${dir}-paths`;
  writeFileSync(list, tracked.filter((p) => !notText.test(p)).map((p) => `:(literal,top)${p}`).join("\0"));
  git(dir, `--work-tree=${tree}`, "checkout", "-q", "-f", sha, `--pathspec-from-file=${list}`, "--pathspec-file-nul");
  rmSync(list);
  return { tree, tracked };
}

export const beforeTexts = (dir, base, changes) => new Map(changes.filter((c) => c.status !== "A" && isSource(c.old ?? c.path)).map((c) => [c.old ?? c.path, git(dir, "show", `${base}:${c.old ?? c.path}`)]));

async function signals(p, changes, before, tree, dir, head, purpose, signal) {
  const scoreable = changes.filter((c) => c.status !== "D" && isSource(c.path));
  const perFile = await io.analyzerFiles(tree, scoreable.map((c) => c.path));
  let tokens = 0;
  const one = async (path, text) => { const r = await scoreFile(path, text, purpose, signal); tokens += r.inputTokens ?? 0; return r; };
  const outcomes = await mapLimit(scoreable, 4, async (c) => {
    const now = await one(c.path, git(dir, "show", `${head}:${c.path}`));
    const was = c.status === "A" ? null : await one(c.old ?? c.path, before.get(c.old ?? c.path));
    const base = was === null ? null : was.status === "scored" ? was.score : undefined;
    return now.status === "scored" ? { path: c.path, status: "scored", score: now.score, base, lines: now.lines, functions: perFile[c.path]?.functions } : { path: c.path, status: "unscored", lines: now.lines, reason: now.reason };
  });
  const scored = outcomes.filter((o) => o.status === "scored");
  const deltas = scored.filter((o) => typeof o.base === "number").map((o) => o.score - o.base);
  const misses = scored.length ? p.evaluateGate(outcomes, p.DEFAULT_GATE).misses : null;
  // gate_new: no new file misses its bar; gate_changed: no changed file (or moved-code group) falls under its own held score.
  const none = (isNew) => (misses ? Number(!misses.some((m) => m.why.startsWith("new ") === isNew)) : "");
  const size = p.measureSize(changes.filter((c) => isSource(c.path)).map((c) => ({ filename: c.path, changes: c.lines ?? 0 })));
  return {
    outcomes, cost: tokens * PRICE_PER_TOKEN,
    values: {
      lines: changes.reduce((s, c) => s + (c.lines ?? 0), 0), files: changes.length, tests: Number(changes.some((c) => isTestFile(c.path) || (c.old && isTestFile(c.old)))),
      score: p.prScore(outcomes).score ?? "", gate: scored.length ? Number(p.evaluateGate(outcomes, p.DEFAULT_GATE).passed) : "", min_delta: deltas.length ? Math.round(Math.min(...deltas) * 1000) / 1000 : "",
      size_warning: Number(p.isTooBig(size)), gate_new: none(true), gate_changed: none(false),
    },
  };
}

async function grade(role) {
  if (role === "test" && !frozen()) throw new Stop("no freeze commit: no PR of a test repository is graded");
  io.checkCheckouts();
  const [p, checks] = [await product(), B ? { NOT_TEXT: (await import("./s3-checks.mjs")).NOT_TEXT, runChecks: null } : await import("./s3-checks.mjs")];
  const done = new Set(readJsonl(ROWS).map((r) => `${r.repo}#${r.pr}`));
  const byRepo = Map.groupBy(readJsonl(join(DATA, "heads.jsonl")).filter((h) => h.role === role && !done.has(`${h.repo}#${h.pr}`)), (h) => h.repo);
  const dir = join(DATA, "work", "repo");
  for (const [repo, list] of byRepo) {
    guard();
    let opened = false;
    for (const h of list) {
      const row = Object.fromEntries(COLUMNS.map((c) => [c, h[c] ?? ""]));
      const started = Date.now(), signal = AbortSignal.timeout(PR_MS);
      if (!h.status) {
        try {
          if (!opened) { openRepo(repo, dir); opened = true; }
          fetchCommits(dir, h.base, h.head);
          const changes = diffOf(dir, h.base, h.head);
          const n = changes.filter((c) => c.status !== "D" && isSource(c.path)).length;
          if (n === 0 || n > MAX_FILES) row.status = "excluded_files";
          else {
            const { tree, tracked } = checkout(dir, h.head, checks.NOT_TEXT);
            const before = beforeTexts(dir, h.base, changes);
            const got = await signals(p, changes, before, tree, dir, h.head, `${repo}#${h.pr}`, signal);
            signal.throwIfAborted();
            const found = B ? null : checks.runChecks({ dir: tree, tracked, changes, before, isSource, isTest: isTestFile });
            signal.throwIfAborted();
            const flags = found ? { unfinished: found.filter((f) => f.rule !== "M").length, mixed: Number(found.some((f) => f.rule === "M")) } : {};
            Object.assign(row, got.values, flags, { status: "ok", cost: got.cost.toFixed(5) });
            append(FINDINGS, { repo, pr: h.pr, role, head: h.head, base: h.base, found, outcomes: got.outcomes });
          }
        } catch (err) {
          row.status = signal.aborted || err.code === "ETIMEDOUT" ? "timeout" : "error";
          append(join(DATA, "errors.jsonl"), { repo, pr: h.pr, error: String(err.stderr || err.stack || err).slice(0, 1500) });
        }
      }
      row.seconds = ((Date.now() - started) / 1000).toFixed(1);
      append(ROWS, row);
      log(repo, h.pr, row.status, `${row.seconds} s`, row.status === "ok" ? (B ? `gate ${row.gate} new ${row.gate_new} changed ${row.gate_changed} US$${row.cost}` : `unfinished ${row.unfinished} mixed ${row.mixed} US$${row.cost}`) : "");
    }
    for (const d of [dir, `${dir}-tree`]) rmSync(d, { recursive: true, force: true });
  }
  log(`done ${role}, spent US$${spent().toFixed(3)}`);
}

async function setup() {
  io.checkCheckouts();
  const p = await product();
  const at = (d) => execFileSync("git", ["-C", d, "rev-parse", "HEAD"], { encoding: "utf8" }).trim();
  const version = (d, name) => JSON.parse(readFileSync(join(d, "node_modules", name, "package.json"), "utf8")).version;
  writeFileSync(SETUP, JSON.stringify({
    date: new Date().toISOString(), engine: `${ENGINE} (local wrangler dev, research score, noCache)`, price_per_input_token_usd: PRICE_PER_TOKEN,
    mergegrade_app: at(APP), mergegrade_analyzer: at(ANALYZER),
    functions: { prScore: "app:src/feedback/score.ts", evaluateGate: "app:src/feedback/gate.ts", "measureSize, isTooBig": "app:src/feedback/pr-size.ts", DEFAULT_GATE: "app:src/setup/quality.ts", isSource: "analyzer:src/paths.mjs", isTestFile: "analyzer:src/tests.mjs", "functions per file": "analyzer:src/analyze.mjs (mode pr)" },
    default_gate: p.DEFAULT_GATE, node: process.version, python: execFileSync("python3", ["--version"], { encoding: "utf8" }).trim(), typescript_of_the_checks: version(ANALYZER, "typescript"), checks_sha256: null,
  }, null, 2) + "\n");
}

function freeze() {
  const s = JSON.parse(readFileSync(SETUP, "utf8"));
  s.checks_sha256 = Object.fromEntries(CHECKS.map((f) => [f, sha256(join(HERE, f))]));
  writeFileSync(SETUP, JSON.stringify(s, null, 2) + "\n");
}

/** The committed and pushed s3-setup.json holds the hashes of the check scripts as they are now. */
function frozen() {
  try {
    git(HERE, "fetch", "-q", "origin", "claude/project-thread-slp3yq");
    const was = JSON.parse(git(HERE, "show", "FETCH_HEAD:s3/s3-setup.json")).checks_sha256;
    return !!was && CHECKS.every((f) => was[f] === sha256(join(HERE, f)) && createHash("sha256").update(git(HERE, "show", `FETCH_HEAD:s3/${f}`)).digest("hex") === was[f]);
  } catch { return false; }
}

const cell = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replaceAll('"', '""')}"` : String(v));
function csv() {
  const rows = new Map(readJsonl(ROWS).map((r) => [`${r.repo}#${r.pr}`, r]));
  // The dev PRs were graded with a draft of the checks; their two columns are the frozen scripts' (`recheck dev`).
  for (const r of readJsonl(join(DATA, "recheck.jsonl"))) {
    const row = rows.get(`${r.repo}#${r.pr}`);
    if (row?.role === "dev") Object.assign(row, { unfinished: r.found.filter((f) => f.rule !== "M").length, mixed: Number(r.found.some((f) => f.rule === "M")) });
  }
  const order = readFileSync(join(HERE, B ? "s3b-sample.csv" : "s3-sample.csv"), "utf8").trim().split("\n").slice(1).map((l) => l.split(","));
  writeFileSync(join(HERE, B ? "s3b-prs.csv" : "s3-prs.csv"), [COLUMNS, ...order.map((o) => rows.get(`${o[0]}#${o[2]}`)).filter(Boolean).map((r) => COLUMNS.map((c) => cell(r[c])))].map((r) => r.join(",")).join("\n") + "\n");
}

/** The checks alone on the dev PRs that were graded, into recheck.jsonl. */
async function recheck(role) {
  if (role !== "dev") throw new Stop("only the dev repositories");
  const checks = await import("./s3-checks.mjs");
  const out = join(DATA, "recheck.jsonl");
  rmSync(out, { force: true });
  const dir = join(DATA, "work", "recheck");
  for (const [repo, list] of Map.groupBy(readJsonl(FINDINGS).filter((f) => f.role === "dev"), (f) => f.repo)) {
    guard();
    openRepo(repo, dir);
    for (const f of list) {
      fetchCommits(dir, f.base, f.head);
      const changes = diffOf(dir, f.base, f.head);
      const { tree, tracked } = checkout(dir, f.head, checks.NOT_TEXT);
      const t = Date.now();
      const found = checks.runChecks({ dir: tree, tracked, changes, before: beforeTexts(dir, f.base, changes), isSource, isTest: isTestFile });
      append(out, { repo, pr: f.pr, ms: Date.now() - t, found });
      log(repo, f.pr, found.map((x) => `${x.rule}:${x.old ?? x.name ?? x.cosmetic.length}`).join(" "), `${Date.now() - t} ms`);
    }
    for (const d of [dir, `${dir}-tree`]) rmSync(d, { recursive: true, force: true });
  }
  log("done recheck");
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [cmd, role] = process.argv.slice(2);
  const commands = { setup, freeze, csv, frozen: () => process.exit(frozen() ? 0 : 1), grade: () => grade(role), recheck: () => recheck(role) };
  try { await commands[cmd](); } catch (err) { if (!(err instanceof Stop)) throw err; log("STOPPED:", err.message); process.exitCode = 2; }
}
