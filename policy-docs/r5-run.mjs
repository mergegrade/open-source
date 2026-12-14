// R5 on the Mac mini (PREREGISTRATION-R5.md): repository setup and the task check, then the runs.
// Modelled on grader-validity/h15-run.mjs and the X1 harness. side_of and message_of come from the
// cloud's r5_tasks.py through r5_runhelp.py, not a port. Everything with outside code, documents,
// commit messages or agent output stays in R5_DATA (default ~/r5-data).
//
//   node r5-run.mjs install <repo>                     install the base of the repository's first candidate (minutes printed)
//   node r5-run.mjs check <repo>                       task check of the repository's candidates in order, stopping at 5 passes
//   node r5-run.mjs checkone <candidate>               task check of one more candidate (for the smoke runs)
//   node r5-run.mjs setlog <repo> <status> <reason> <minutes>   record a repository in r5-setup-log.csv
//   node r5-run.mjs tasks                              r5-tasks.csv from the qualified repositories (first 5 passes each)
//   INTERNAL_TOKEN=… node r5-run.mjs run               the main runs in r5-schedule.csv order (resumable)
//   INTERNAL_TOKEN=… node r5-run.mjs smoke <candidate> both conditions on a passing candidate not among the tasks (smoke.jsonl)
//
// r5-repos.json, per repository: { install: [[cmd, ...args]], test: [cmd, ...args] (test paths are
// appended), typecheck: [[cmd, ...args]] | null, bash: ["Bash(...)"], env: {} }.
import { execFileSync, spawnSync } from "node:child_process";
import { appendFileSync, existsSync, lstatSync, mkdirSync, readdirSync, readFileSync, realpathSync, rmSync, statfsSync, symlinkSync, unlinkSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { claudeFlags, nodeModulesDirs } from "../agent-pairs/harness.mjs";
import { runCost } from "../agent-pairs/x1.mjs";
import { CHECK_COLUMNS, codeChanges, installKey, nameTasks, numstat, parseCsv, RUN_COLUMNS, scoredPaths, SETUP_COLUMNS, TASK_COLUMNS, taskFiles, taskPrompt, toCsv } from "./r5-lib.mjs";

const HERE = import.meta.dirname;
const DATA = resolve(process.env.R5_DATA ?? join(homedir(), "r5-data"));
const ENGINE = process.env.R5_ENGINE ?? "http://127.0.0.1:8787";
const TOKEN = process.env.INTERNAL_TOKEN;
delete process.env.INTERNAL_TOKEN; // no child process inherits it
const MODEL = "claude-sonnet-5-5";
const AGENT_MS = 15 * 60_000;
const CHECK_MS = 5 * 60_000;
const INSTALL_MS = 15 * 60_000;
const TYPECHECK_MS = 10 * 60_000;
const MAX_RERUNS = 2;
const ENGINE_CAP = 1;
const PRICE_PER_TOKEN = 0.24e-6;

const log = (...a) => console.error(new Date().toISOString().slice(11, 19), ...a);
const ensure = (d) => (mkdirSync(d, { recursive: true }), d);
const readCsv = (name) => (existsSync(join(HERE, name)) ? parseCsv(readFileSync(join(HERE, name), "utf8")) : []);
const readJsonl = (p) => (existsSync(p) ? readFileSync(p, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);
const repos = () => JSON.parse(readFileSync(join(HERE, "r5-repos.json"), "utf8"));
const slug = (repo) => repo.replace("/", "__");
const cloneOf = (repo) => join(DATA, "clones", slug(repo));
const git = (cwd, ...args) => execFileSync("git", args, { cwd, encoding: "utf8", maxBuffer: 1 << 30 });
const gitBuf = (cwd, ...args) => execFileSync("git", args, { cwd, maxBuffer: 1 << 30 });
const py = (...args) => JSON.parse(execFileSync("python3", [join(HERE, "r5_runhelp.py"), ...args], { encoding: "utf8", maxBuffer: 1 << 28 }));

/** Stops the script when the data volume has less than 10 GB free (the disk filled once in setup).
 *  Called before each install, each task check and each run. */
function diskGuard() {
  const s = statfsSync(DATA);
  const freeGb = (s.bavail * s.bsize) / 1e9;
  if (freeGb < 10) throw new Error(`only ${freeGb.toFixed(1)} GB free under ${DATA}: stopped`);
}

/** Writes `data` (or deletes when null) at `path` inside `root` without following a symbolic link.
 *  Before anything changes, every folder on the way from `root` is checked with lstat: a path through a
 *  linked folder is refused. Then a link at the path itself is removed, not followed. */
function safeWrite(root, path, data) {
  const parts = path.split("/");
  if (parts.some((p) => p === ".." || p === "") || path.startsWith("/")) throw new Error(`refusing ${path}: not a plain relative path`);
  let dir = root;
  for (const part of parts.slice(0, -1)) {
    dir = join(dir, part);
    let st;
    try { st = lstatSync(dir); } catch { st = null; }
    if (st?.isSymbolicLink()) throw new Error(`refusing ${path}: ${dir} is a symbolic link`);
    if (!st) { if (data == null) return; mkdirSync(dir); }
  }
  const target = join(root, path);
  let st;
  try { st = lstatSync(target); } catch { st = null; }
  if (st?.isSymbolicLink()) unlinkSync(target);
  if (data == null) return rmSync(target, { force: true });
  writeFileSync(target, data);
}

/** A command, never throwing: { ok, timedOut, code, out (tail), seconds }. */
function sh([cmd, ...args], cwd, timeout, env = {}) {
  const t0 = Date.now();
  const r = spawnSync(cmd, args, { cwd, encoding: "utf8", timeout, maxBuffer: 1 << 30, env: { ...process.env, CI: "true", ...env } });
  const timedOut = r.error?.code === "ETIMEDOUT";
  return { ok: r.status === 0 && !r.error, timedOut, code: r.status, out: `${r.stdout ?? ""}\n${r.stderr ?? ""}`.slice(-4000), seconds: Math.round((Date.now() - t0) / 1000) };
}

/** The install for a tree: one per repository and install key, shared by every tree with that key. */
function installFor(repo, rev, spec) {
  const key = installKey(git(cloneOf(repo), "ls-tree", "-r", rev));
  const dir = join(DATA, "installs", slug(repo), key);
  const done = join(dir, ".r5-installed.json");
  if (existsSync(done)) return { dir, ...JSON.parse(readFileSync(done, "utf8")) };
  // One install per repository: a tree whose install files differ replaces the earlier install.
  rmSync(join(DATA, "installs", slug(repo)), { recursive: true, force: true });
  diskGuard();
  rmSync(dir, { recursive: true, force: true });
  ensure(dir);
  execFileSync("tar", ["-x", "-C", dir], { input: gitBuf(cloneOf(repo), "archive", "--format=tar", rev), maxBuffer: 1 << 30 });
  const t0 = Date.now();
  let result = { ok: true };
  for (const cmd of spec.install) {
    const left = INSTALL_MS - (Date.now() - t0);
    result = left > 0 ? sh(cmd, dir, left, spec.env) : { ok: false, timedOut: true, out: "" };
    if (!result.ok) break;
  }
  const info = { ok: result.ok, timedOut: !!result.timedOut, minutes: Math.round((Date.now() - t0) / 600) / 100, rev };
  writeFileSync(join(dir, "install.log"), result.out ?? "");
  if (info.ok) writeFileSync(done, JSON.stringify(info));
  return { dir, ...info };
}

/** The install's `nm` folder rebuilt in `dest` entry by entry: each package links to the install's copy,
 *  except a workspace link (one that resolves into the install's own source tree, outside any
 *  node_modules), which links to the same package in `dest`, so cross-package imports read the tree
 *  under test, not the install's base copy. */
function linkDeps(installDir, nm, dest) {
  const realInstall = realpathSync(installDir);
  // The tree comes from an outside repository and may hold symbolic links: the folder that gets
  // node_modules must resolve inside `dest`, and node_modules itself must not exist yet.
  const realDest = realpathSync(dest);
  const parent = realpathSync(join(dest, nm, ".."));
  if (parent !== realDest && !parent.startsWith(realDest + "/")) throw new Error(`refusing to link ${nm}: its folder resolves outside the tree`);
  let st = null;
  try { st = lstatSync(join(dest, nm)); } catch { /* absent */ }
  if (st) throw new Error(`refusing to link ${nm}: it already exists in the tree`);
  const linkEntries = (rel) => {
    mkdirSync(join(dest, rel), { recursive: true });
    for (const e of readdirSync(join(installDir, rel), { withFileTypes: true })) {
      const from = join(installDir, rel, e.name);
      const to = join(dest, rel, e.name);
      if (e.isDirectory() && e.name.startsWith("@")) { linkEntries(join(rel, e.name)); continue; }
      let target = from;
      if (e.isSymbolicLink()) {
        let real = null;
        try { real = realpathSync(from); } catch { /* dangling */ }
        if (real && real.startsWith(realInstall + "/") && !real.slice(realInstall.length).includes("/node_modules/")) target = join(dest, real.slice(realInstall.length + 1));
      }
      symlinkSync(target, to);
    }
  };
  linkEntries(nm);
}

/** A history-free tree of `rev` at `dest`, `overlay` (path -> Buffer, or null to delete) written over
 *  it without writing through a symbolic link, the install's dependencies linked in, and with
 *  `commit` one commit named "start". */
function snapshot(repo, rev, dest, install, overlay = {}, commit = false) {
  rmSync(dest, { recursive: true, force: true });
  ensure(dest);
  execFileSync("tar", ["-x", "-C", dest], { input: gitBuf(cloneOf(repo), "archive", "--format=tar", rev), maxBuffer: 1 << 30 });
  for (const [path, data] of Object.entries(overlay)) safeWrite(dest, path, data);
  for (const nm of nodeModulesDirs(install.dir)) if (existsSync(join(dest, nm, "..")) && !existsSync(join(dest, nm))) linkDeps(install.dir, nm, dest);
  for (const venv of [".venv", "venv"]) if (existsSync(join(install.dir, venv)) && !existsSync(join(dest, venv))) symlinkSync(join(install.dir, venv), join(dest, venv));
  if (commit) {
    const env = { ...process.env, GIT_AUTHOR_NAME: "r5", GIT_AUTHOR_EMAIL: "r5@example.invalid", GIT_COMMITTER_NAME: "r5", GIT_COMMITTER_EMAIL: "r5@example.invalid" };
    for (const args of [["init", "-q"], ["add", "-A"], ["commit", "-q", "--no-verify", "-m", "start"]]) execFileSync("git", args, { cwd: dest, env, maxBuffer: 1 << 30 });
  }
  return dest;
}

/** The commit's laid-over files as an overlay (commit version, or null when the commit deletes it). */
function laidOverlay(repo, commit, laid) {
  return Object.fromEntries(laid.map((f) => [f.path, f.status === "D" ? null : gitBuf(cloneOf(repo), "show", `${commit}:${f.path}`)]));
}

const candidatesOf = (repo) => readCsv("r5-task-candidates.csv").filter((c) => c.repo === repo);
const checkPath = () => join(DATA, "task-check.jsonl");
const writeCheckCsv = () => writeFileSync(join(HERE, "r5-task-check.csv"), toCsv(readJsonl(checkPath()), CHECK_COLUMNS));

/** Task check of one candidate (preregistration, "Tasks"). */
function checkOne(c, spec) {
  const files = py("files", cloneOf(c.repo), c.commit);
  const { tests, laid } = taskFiles(files);
  const t0 = Date.now();
  const row = { candidate: c.candidate, repo: c.repo, base_fails: "", real_passes: "", seconds: 0, status: "failed", reason: "" };
  if (!tests.length) return { ...row, reason: "no test file to run" };
  const install = installFor(c.repo, c.base, spec);
  if (!install.ok) return { ...row, status: "install_failed", reason: install.timedOut ? "install over 15 minutes" : "install failed" };
  const work = join(DATA, "work", "check");
  const out = join(ensure(join(DATA, "checks", c.candidate)));
  snapshot(c.repo, c.base, work, install, laidOverlay(c.repo, c.commit, laid), true);
  const base = sh([...spec.test, ...tests], work, CHECK_MS, spec.env);
  writeFileSync(join(out, "base.log"), base.out);
  row.base_fails = base.ok ? 0 : 1;
  const realInstall = installFor(c.repo, c.commit, spec);
  snapshot(c.repo, c.commit, work, realInstall.ok ? realInstall : install, {}, true);
  const real = sh([...spec.test, ...tests], work, CHECK_MS, spec.env);
  writeFileSync(join(out, "real.log"), real.out);
  row.real_passes = real.ok ? 1 : 0;
  row.seconds = Math.round((Date.now() - t0) / 1000);
  if (base.timedOut || real.timedOut) row.reason = `${base.timedOut ? "base" : "real"} run over 5 minutes`;
  else if (base.ok) row.reason = "tests pass at the base";
  else if (!real.ok) row.reason = "tests fail on the commit's tree";
  row.status = !base.ok && !base.timedOut && real.ok ? "passed" : "failed";
  return row;
}

/** Removes the check snapshot (the logs stay under checks/). */
const dropCheckWork = () => rmSync(join(DATA, "work", "check"), { recursive: true, force: true });

function check(repo) {
  const spec = repos()[repo];
  if (!spec) throw new Error(`${repo} has no entry in r5-repos.json`);
  const done = readJsonl(checkPath());
  let passed = done.filter((r) => r.repo === repo && r.status === "passed").length;
  for (const c of candidatesOf(repo)) {
    if (passed >= 5) break;
    if (done.some((r) => r.candidate === c.candidate)) continue;
    diskGuard();
    let row;
    try { row = checkOne(c, spec); } finally { dropCheckWork(); }
    appendFileSync(checkPath(), JSON.stringify(row) + "\n");
    writeCheckCsv();
    log(c.candidate, row.status, row.reason, `${row.seconds}s`);
    if (row.status === "install_failed") break;
    if (row.status === "passed") passed++;
  }
  dropCheckWork();
  log(`${repo}: ${passed} passed`);
}

function setlog(repo, status, reason, minutes) {
  const pool = readCsv("r5-pool.csv");
  const order = pool.find((p) => p.repo === repo)?.order ?? "";
  const rows = readCsv("r5-setup-log.csv").filter((r) => r.repo !== repo);
  rows.push({ order, repo, status, reason, minutes });
  rows.sort((a, b) => Number(a.order) - Number(b.order));
  writeFileSync(join(HERE, "r5-setup-log.csv"), toCsv(rows, SETUP_COLUMNS));
}

function tasks() {
  const qualified = readCsv("r5-setup-log.csv").filter((r) => r.status === "qualified").sort((a, b) => Number(a.order) - Number(b.order)).slice(0, 6);
  const checks = readJsonl(checkPath());
  const passed = [];
  for (const q of qualified) {
    for (const c of candidatesOf(q.repo)) {
      if (!checks.some((r) => r.candidate === c.candidate && r.status === "passed")) continue;
      if (passed.filter((p) => p.repo === q.repo).length >= 5) break;
      const { tests } = taskFiles(py("files", cloneOf(c.repo), c.commit));
      passed.push({ candidate: c.candidate, repo: c.repo, commit: c.commit, base: c.base, test_paths: tests.join(" ") });
    }
  }
  writeFileSync(join(HERE, "r5-tasks.csv"), toCsv(nameTasks(passed), TASK_COLUMNS));
  log(`${passed.length} tasks from ${qualified.length} repositories`);
}

// ---- runs ----

/** The engine must answer before a run is scored: three tries (a stale keep-alive connection can
 *  fail once after a long agent run), then the script stops instead of leaving the score empty. */
async function requireEngine() {
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const r = await fetch(`${ENGINE}/`, { signal: AbortSignal.timeout(5000) });
      if (r.status < 500) return;
    } catch { /* retry */ }
    await new Promise((ok) => setTimeout(ok, 2000));
  }
  throw new Error(`local engine at ${ENGINE} does not answer: start it before runs`);
}

const ledger = () => join(DATA, "engine.jsonl");
const spent = () => readJsonl(ledger()).reduce((s, l) => s + (l.inputTokens ?? 0) * PRICE_PER_TOKEN, 0);

async function scoreLocal(path, source, purpose, { ledgerPath = ledger(), cap = ENGINE_CAP } = {}) {
  if (!/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(ENGINE)) throw new Error("R5_ENGINE must be local");
  const spentHere = readJsonl(ledgerPath).reduce((s, l) => s + (l.inputTokens ?? 0) * PRICE_PER_TOKEN, 0);
  if (spentHere >= cap) throw new Error(`engine spend reached US$${cap}`);
  if (!TOKEN) throw new Error("set INTERNAL_TOKEN");
  let res;
  for (let attempt = 1; ; attempt++) {
    try {
      res = await fetch(`${ENGINE}/internal/score-file`, { method: "POST", headers: { authorization: `Bearer ${TOKEN}`, "content-type": "application/json" }, body: JSON.stringify({ path, source, noCache: true }) });
      break;
    } catch (err) {
      if (attempt >= 3) throw err;
    }
  }
  if (res.status !== 200) throw new Error(`engine ${res.status} for ${path}`);
  const r = (await res.json()).result ?? {};
  appendFileSync(ledgerPath, JSON.stringify({ at: new Date().toISOString(), purpose, path, status: r.status, inputTokens: r.inputTokens ?? 0 }) + "\n");
  return r;
}

function agent(prompt, dir, spec) {
  const t0 = Date.now();
  const r = spawnSync("claude", ["-p", prompt, "--model", MODEL, ...claudeFlags(spec.bash)], { cwd: dir, encoding: "utf8", timeout: AGENT_MS, maxBuffer: 1 << 30, env: { ...process.env, ...spec.env } });
  const timedOut = r.error?.code === "ETIMEDOUT";
  return { stream: r.stdout ?? "", stderr: r.stderr ?? "", exitCode: r.status, timedOut, seconds: Math.round((Date.now() - t0) / 1000) };
}

function harnessError({ timedOut, exitCode, stream }) {
  if (timedOut) return false;
  const result = stream.split("\n").filter((l) => l.startsWith("{")).map((l) => { try { return JSON.parse(l); } catch { return null; } }).findLast((e) => e?.type === "result");
  return exitCode !== 0 || !result || result.is_error === true;
}

/** The condition's documents as an overlay: every file under docs/<task>/<condition>/. */
function docsOverlay(task, condition) {
  const root = join(DATA, "docs", task, condition);
  if (!existsSync(root)) throw new Error(`no documents for ${task} ${condition}: run r5_docs.py prepare`);
  const files = execFileSync("find", [".", "-type", "f"], { cwd: root, encoding: "utf8" }).split("\n").filter(Boolean).map((p) => p.replace(/^\.\//, ""));
  return Object.fromEntries(files.map((p) => [p, readFileSync(join(root, p))]));
}

/** The outside repository's own Claude Code settings, deleted from every run snapshot in both
 *  conditions: the agent runs with --setting-sources project, so its hooks, permissions or env would
 *  otherwise run here. Everything else under .claude/ stays. */
const NO_REPO_SETTINGS = { ".claude/settings.json": null, ".claude/settings.local.json": null };

/** One run of task `t` ({task, candidate, repo, commit, base, test_paths}) under `condition`. */
async function runOne(t, condition, seq, out) {
  const spec = repos()[t.repo];
  const files = py("files", cloneOf(t.repo), t.commit);
  const { tests, laid } = taskFiles(files);
  const laidOver = laidOverlay(t.repo, t.commit, laid);
  const prompt = taskPrompt(py("message", cloneOf(t.repo), t.commit), tests);
  ensure(out);
  writeFileSync(join(out, "prompt.txt"), prompt);
  const install = installFor(t.repo, t.base, spec);
  if (!install.ok) throw new Error(`install failed for ${t.repo} ${t.base}`);
  const work = join(DATA, "work", "run");
  let a;
  let attempts = 0;
  for (;;) {
    attempts++;
    snapshot(t.repo, t.base, work, install, { ...laidOver, ...docsOverlay(t.task, condition), ...NO_REPO_SETTINGS }, true);
    a = agent(prompt, work, spec);
    writeFileSync(join(out, `stream-${attempts}.jsonl`), a.stream);
    if (a.stderr) writeFileSync(join(out, `stderr-${attempts}.txt`), a.stderr);
    if (!harnessError(a) || attempts > MAX_RERUNS) break;
    log(t.task, condition, `harness error (exit ${a.exitCode}), re-run ${attempts}`);
  }
  const status = a.timedOut ? "timeout" : harnessError(a) ? "error" : "ok";
  // Restore the laid-over files to the commit's version, then measure. The agent may have left
  // symbolic links: never write through one, never outside the work tree.
  for (const [path, data] of Object.entries(laidOver)) safeWrite(work, path, data);
  git(work, "add", "-A");
  const changes = codeChanges(git(work, "diff", "--cached", "--name-status", "--no-renames", "HEAD"), laid.map((f) => f.path));
  const paths = changes.map((c) => c.path);
  const diff = paths.length ? git(work, "diff", "--cached", "--no-renames", "HEAD", "--", ...paths) : "";
  writeFileSync(join(out, "diff.patch"), diff);
  const counts = paths.length ? numstat(git(work, "diff", "--cached", "--numstat", "--no-renames", "HEAD", "--", ...paths)) : {};
  const tests_ok = sh([...spec.test, ...tests], work, CHECK_MS, spec.env).ok ? 1 : 0;
  let typecheck_ok = "";
  if (spec.typecheck) typecheck_ok = spec.typecheck.every((cmd) => sh(cmd, work, TYPECHECK_MS, spec.env).ok) ? 1 : 0;
  let score_mean = "";
  let scored_files = "";
  await requireEngine();
  {
    const sides = paths.length ? py("side", ...paths) : {};
    const toScore = scoredPaths(changes, counts, sides);
    const scores = [];
    for (const p of toScore) {
      // From the git index (after `git add -A`), not the disk: a symbolic link the agent made is
      // scored as its link text, never followed.
      const r = await scoreLocal(p, git(work, "show", `:${p}`), `${t.task}-${condition}`);
      if (r.status === "scored") scores.push(r.score);
    }
    scored_files = scores.length;
    score_mean = scores.length ? Math.round((scores.reduce((s, x) => s + x, 0) / scores.length) * 10) / 10 : "";
  }
  let cost = {};
  try { cost = runCost(a.stream); } catch { cost = {}; }
  const sum = (k) => Object.values(counts).reduce((s, c) => s + c[k], 0);
  return {
    task: t.task, condition, seq, status, attempts, seconds: a.seconds,
    cost_usd: cost.costUsd ?? "", input_tokens: cost.inputTokens ?? "", output_tokens: cost.outputTokens ?? "", turns: cost.turns ?? "",
    changed_files: changes.length, added_lines: sum("added"), deleted_lines: sum("deleted"), tests_ok, typecheck_ok, score_mean, scored_files,
  };
}

async function run() {
  const byTask = new Map(readCsv("r5-tasks.csv").map((t) => [t.task, t]));
  const runsPath = join(DATA, "runs.jsonl");
  const done = new Set(readJsonl(runsPath).map((r) => `${r.task}:${r.condition}`));
  for (const s of readCsv("r5-schedule.csv")) {
    if (done.has(`${s.task}:${s.condition}`)) continue;
    diskGuard();
    log(`run ${s.seq} ${s.task} ${s.condition} start`);
    const row = await runOne(byTask.get(s.task), s.condition, Number(s.seq), join(DATA, "runs", `${s.task}-${s.condition}`));
    appendFileSync(runsPath, JSON.stringify(row) + "\n");
    writeFileSync(join(HERE, "r5-runs.csv"), toCsv(readJsonl(runsPath), RUN_COLUMNS));
    log(`run ${s.seq} ${s.task} ${s.condition} ${row.status} tests=${row.tests_ok} +${row.added_lines} ${row.seconds}s $${row.cost_usd}`);
  }
}

async function smoke(candidate) {
  if (readCsv("r5-tasks.csv").some((t) => t.candidate === candidate)) throw new Error(`${candidate} is a task`);
  const c = readCsv("r5-task-candidates.csv").find((x) => x.candidate === candidate);
  if (!readJsonl(checkPath()).some((r) => r.candidate === candidate && r.status === "passed")) throw new Error(`${candidate} did not pass the check`);
  const t = { task: "smoke", candidate, repo: c.repo, commit: c.commit, base: c.base };
  rmSync(join(DATA, "docs", "smoke"), { recursive: true, force: true });
  log("smoke documents", JSON.stringify(py("docs", cloneOf(c.repo), c.repo, c.base, join(DATA, "docs", "smoke")).files));
  const done = new Set(readJsonl(join(DATA, "smoke.jsonl")).map((r) => r.condition));
  for (const condition of ["with", "without"]) {
    if (done.has(condition)) continue;
    diskGuard();
    const row = await runOne(t, condition, 0, join(DATA, "smoke", condition));
    appendFileSync(join(DATA, "smoke.jsonl"), JSON.stringify(row) + "\n");
    log("smoke", condition, JSON.stringify(row));
  }
}

// R6 (r6-run.mjs) builds on these; the commands below run only when this file is the script.
export { DATA, HERE, MODEL, AGENT_MS, CHECK_MS, TYPECHECK_MS, MAX_RERUNS, PRICE_PER_TOKEN, NO_REPO_SETTINGS, log, ensure, readCsv, readJsonl, repos, slug, cloneOf, git, py, diskGuard, safeWrite, sh, installFor, snapshot, laidOverlay, docsOverlay, requireEngine, scoreLocal, agent, harnessError };

const [step, ...args] = process.argv.slice(2);
if (import.meta.url !== `file://${process.argv[1]}`) { /* imported */ }
else if ((ensure(DATA), step === "install")) {
  const c = candidatesOf(args[0])[0];
  log(JSON.stringify(installFor(args[0], c.base, repos()[args[0]])));
} else if (step === "check") check(args[0]);
else if (step === "checkone") {
  // One candidate outside the first five passes: the smoke runs' extra candidate.
  const c = readCsv("r5-task-candidates.csv").find((x) => x.candidate === args[0]);
  if (readJsonl(checkPath()).some((r) => r.candidate === c.candidate)) throw new Error(`${c.candidate} already checked`);
  diskGuard();
  let row;
  try { row = checkOne(c, repos()[c.repo]); } finally { dropCheckWork(); }
  appendFileSync(checkPath(), JSON.stringify(row) + "\n");
  writeCheckCsv();
  log(c.candidate, row.status, row.reason, `${row.seconds}s`);
}
else if (step === "setlog") setlog(...args);
else if (step === "tasks") tasks();
else if (step === "run") await run();
else if (step === "smoke") await smoke(args[0]);
else {
  console.error("usage: node r5-run.mjs install|check <repo> | setlog <repo> <status> <reason> <minutes> | tasks | run | smoke <candidate>");
  process.exit(2);
}
