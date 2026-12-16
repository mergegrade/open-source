// S1 on the Mac mini (PREREGISTRATION-S1.md): the task check, then one real task per arm from its
// commit's parent: N as it is, C after a cleanup of the files the task changes, E after a cleanup
// of 3 files next to them. Builds on r5-run.mjs (install, snapshot, agent, measures) and
// r6-run.mjs (fixPrompt's records, footer, denied calls). Everything with outside code, prompts or
// agent output stays in R5_DATA (~/r5-data).
//
//   node s1-run.mjs check <repo>                task check in candidate order until `pick` has 10 tasks (→ s1-task-checks.csv)
//   node s1-run.mjs checkone <repo>             the next unchecked candidate, when no passed one is left for the smoke runs
//   node s1-run.mjs recheck <candidate> …       these candidates again, new rows in place of the old (Amendment 3)
//   INTERNAL_TOKEN=… node s1-run.mjs smoke      the three arms on the first passed candidate that is not a task (→ ~/r5-data/s1-smoke)
//   INTERNAL_TOKEN=… node s1-run.mjs run        the rows of s1-schedule.csv in order (resumable)
//   node s1-run.mjs csv                         rewrite s1-runs.csv from the jsonl file
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { appendFileSync, cpSync, existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statfsSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import {
  AGENT_MS, CHECK_MS, DATA, HERE, MAX_RERUNS, MODEL, NO_REPO_SETTINGS, TYPECHECK_MS, agent, cloneOf, diskGuard, docsOverlay, ensure, git,
  harnessError, installFor, laidOverlay, log, py, readCsv, readJsonl, repos, requireEngine, safeWrite, scoreLocal, sh, snapshot,
} from "./r5-run.mjs";
import { ANALYZER, APP, analyzerFiles, appModules, commitAll, keepOnlyInstallOf, versionOf } from "./r6-run.mjs";
import { codeChanges, numstat, taskFiles, taskPrompt, toCsv } from "./r5-lib.mjs";
import { denials, mean, r6Footer } from "./r6-lib.mjs";
import { amend5Due, bunsSeen, CHECK_COLUMNS, failedTestRuns, keepImports, listedTests, lowestScored, nameStatusZ, RUN_COLUMNS, splitCleanup, testRuns, toolEnv, withYarnRelease, words, YARN_SCRIPT } from "./s1-lib.mjs";
import { runCost } from "../agent-pairs/x1.mjs";

const ENGINE_CAP = 5;
const PER_REPO = 10;
const TOTAL = 30;
const WORK = join(DATA, "work", "s1");
const CACHE = join(DATA, "work", "cache"); // package manager caches for S1's installs, so they can be removed with the work folder
const CACHE_ROOM_GB = 6;
const CHECKS = "s1-task-checks.csv";

const BUN_ARCHON = join(DATA, "tools", "bun-1.4.5"); // Amendment 2
const YARN_ACTUAL = join(DATA, "tools", "yarn"); // Amendment 4
const TOOLS = { "coleam00/Archon": BUN_ARCHON, "actualbudget/actual": YARN_ACTUAL };

/** R5's set-up for the repository, with the yarn release this tree ships and its tool
 *  folder first on PATH: Archon's bun (Amendment 2), actual's yarn (Amendment 4). */
function specOf(repo, rev) {
  const releases = git(cloneOf(repo), "ls-tree", "-r", "--name-only", rev, ".yarn/releases").split("\n").filter(Boolean);
  const spec = withYarnRelease(repos()[repo], releases);
  const env = toolEnv(repo, TOOLS, process.env.PATH);
  if (TOOLS[repo] === BUN_ARCHON && versionOf(join(BUN_ARCHON, "bun"), ["--version"]) !== "1.4.5") throw new Error(`no bun 1.4.5 in ${BUN_ARCHON}`);
  if (TOOLS[repo] === YARN_ACTUAL) writeFileSync(join(ensure(YARN_ACTUAL), "yarn"), YARN_SCRIPT, { mode: 0o755 });
  if (TOOLS[repo]) writeFileSync(env.CLAUDE_ENV_FILE, `export PATH="${TOOLS[repo]}:$PATH"\n`);
  return { ...spec, repo, env: { ...spec.env, ...env } };
}

/** The caches grow with every candidate's package versions: emptied when little room is left. */
function trimCache() {
  const s = statfsSync(DATA);
  if ((s.bavail * s.bsize) / 1e9 < CACHE_ROOM_GB) rmSync(CACHE, { recursive: true, force: true });
}

function install(repo, rev, spec) {
  keepOnlyInstallOf(repo);
  trimCache();
  diskGuard();
  return installFor(repo, rev, { ...spec, env: { ...spec.env, npm_config_cache: join(CACHE, "npm"), BUN_INSTALL_CACHE_DIR: join(CACHE, "bun") } });
}

/** Stops what a timed-out command left running: the time limit ends only the process it started, not
 *  that one's children (two of R5's checks kept a core busy for hours). Only processes whose
 *  working folder is inside S1's work tree are stopped. */
function stopLeftovers() {
  let listing = "";
  try { listing = execFileSync("lsof", ["-a", "-d", "cwd", "-u", String(process.getuid()), "-Fpn"], { encoding: "utf8", maxBuffer: 1 << 28, stdio: ["ignore", "pipe", "ignore"] }); } catch (err) { listing = err.stdout ?? ""; }
  let pid = null;
  for (const line of listing.split("\n")) {
    if (line[0] === "p") pid = Number(line.slice(1));
    else if (line[0] === "n" && (line.slice(1) === WORK || line.startsWith(`n${WORK}/`)) && pid !== process.pid) {
      try { process.kill(pid, "SIGKILL"); log(`stopped leftover process ${pid}`); } catch { /* already gone */ }
    }
  }
}

/** A command in the work tree; after a timeout its children are stopped too. */
function command(cmd, dir, timeout, env) {
  const r = sh(cmd, dir, timeout, env);
  if (r.timedOut) stopLeftovers();
  return r;
}

/** Runs `tests`, with `apart` one file at a time (Amendment 5); ok when every command they need
 *  passes, each with its own time limit. */
function testsPass(spec, tests, dir, apart = false) {
  const runs = testRuns(spec.repo, spec.test, tests, apart).map((c) => command(c.cmd, join(dir, c.dir), CHECK_MS, spec.env));
  return { ok: runs.every((r) => r.ok), timedOut: runs.some((r) => r.timedOut), out: runs.map((r) => r.out).join("\n") };
}

/** The type check: "" when the repository has none, else 1 or 0. */
function typecheck(spec, dir, logPath = null) {
  if (!spec.typecheck) return "";
  for (const cmd of spec.typecheck) {
    const r = command(cmd, dir, TYPECHECK_MS, spec.env);
    if (logPath) writeFileSync(logPath, r.out);
    if (!r.ok) return 0;
  }
  return 1;
}

// ---- task check ----

/** { status, reason } of one candidate: the first condition of the preregistration that fails. */
function checkOne(c) {
  const spec = specOf(c.repo, c.base);
  const { tests, laid } = taskFiles(py("files", cloneOf(c.repo), c.commit));
  const failed = (reason) => ({ status: "failed", reason });
  const out = ensure(join(DATA, "s1-checks", c.candidate));
  const inst = install(c.repo, c.base, spec);
  if (!inst.ok) return failed(inst.timedOut ? "install over 15 minutes" : "install failed");
  const tested = (name, list) => {
    const r = testsPass(spec, list, WORK);
    writeFileSync(join(out, `${name}.log`), r.out);
    return r;
  };
  snapshot(c.repo, c.base, WORK, inst, laidOverlay(c.repo, c.commit, laid), true);
  const base = tested("base", tests);
  if (base.timedOut) return failed("base run over 5 minutes");
  if (base.ok) return failed("tests pass at the base");
  const commitInstall = install(c.repo, c.commit, spec);
  if (!commitInstall.ok) return failed("install of the commit's tree failed");
  snapshot(c.repo, c.commit, WORK, commitInstall, {}, true);
  const real = tested("real", tests);
  if (real.timedOut) return failed("commit's tree run over 5 minutes");
  if (!real.ok) return failed("tests fail on the commit's tree");
  if (typecheck(spec, WORK, join(out, "real-typecheck.log")) === 0) return failed("type check fails on the commit's tree");
  const baseInstall = install(c.repo, c.base, spec);
  snapshot(c.repo, c.base, WORK, baseInstall, {}, true);
  const guard = tested("guard", words(c.guard_tests));
  if (guard.timedOut) return failed("guard tests over 5 minutes");
  if (!guard.ok) return failed("guard tests fail at the base");
  if (typecheck(spec, WORK, join(out, "base-typecheck.log")) === 0) return failed("type check fails at the base");
  return { status: "passed", reason: "" };
}

const pick = () => execFileSync("python3", [join(HERE, "s1_tasks.py"), "pick"], { cwd: HERE });

function checkCandidate(c) {
  trimCache();
  diskGuard();
  const t0 = Date.now();
  let r;
  try { r = checkOne(c); } finally { rmSync(WORK, { recursive: true, force: true }); }
  const row = { candidate: c.candidate, ...r, seconds: Math.round((Date.now() - t0) / 1000) };
  const others = readCsv(CHECKS).filter((r) => r.candidate !== c.candidate);
  writeFileSync(join(HERE, CHECKS), toCsv([...others, row].sort((a, b) => (a.candidate < b.candidate ? -1 : 1)), CHECK_COLUMNS));
  log(c.candidate, row.status, row.reason, `${row.seconds}s`);
  return row;
}

function check(repo) {
  if (!repos()[repo]) throw new Error(`${repo} has no entry in r5-repos.json`);
  const enough = () => {
    const tasks = readCsv("s1-tasks.csv");
    return tasks.length >= TOTAL || tasks.filter((t) => t.repo === repo).length >= PER_REPO;
  };
  for (const c of readCsv("s1-task-candidates.csv").filter((x) => x.repo === repo)) {
    if (enough()) break;
    if (readCsv(CHECKS).some((r) => r.candidate === c.candidate)) continue;
    if (checkCandidate(c).status === "passed") pick();
  }
  log(`${repo}: ${readCsv("s1-tasks.csv").filter((t) => t.repo === repo).length} tasks`);
}

/** The named candidates, in candidate order, whether checked before or not; a new row replaces the old. */
function recheck(ids) {
  const chosen = readCsv("s1-task-candidates.csv").filter((c) => ids.includes(c.candidate));
  if (chosen.length !== ids.length) throw new Error("unknown candidate");
  for (const c of chosen) checkCandidate(c);
  pick();
}

function checkNext(repo) {
  const done = new Set(readCsv(CHECKS).map((r) => r.candidate));
  const c = readCsv("s1-task-candidates.csv").find((x) => x.repo === repo && !done.has(x.candidate));
  if (!c) throw new Error(`${repo}: every candidate is checked`);
  checkCandidate(c);
}

// ---- scores (R6's way: a text scored once is not scored again; S1's own ledger and cache) ----

const LEDGER = join(DATA, "s1-engine.jsonl");
const SCORE_CACHE = join(DATA, "s1-scores.jsonl");
const scoreCache = new Map(readJsonl(SCORE_CACHE).map((r) => [r.key, r.result]));
async function score(path, source, purpose) {
  const key = createHash("sha256").update(`${path}\0${source}`).digest("hex");
  if (scoreCache.has(key)) return scoreCache.get(key);
  const r = await scoreLocal(path, source, purpose, { ledgerPath: LEDGER, cap: ENGINE_CAP });
  const result = { status: r.status, score: r.score, criteria: r.criteria, castLines: r.castLines ?? [], lines: r.lines };
  scoreCache.set(key, result);
  appendFileSync(SCORE_CACHE, JSON.stringify({ key, path, result }) + "\n");
  return result;
}

/** Engine results of `paths` at `rev` of the work tree ("" for the index), absent files left out. */
async function scoresAt(paths, rev, purpose) {
  const names = rev ? git(WORK, "ls-tree", "-r", "--name-only", "-z", rev) : git(WORK, "ls-files", "-z");
  const there = new Set(names.split("\0"));
  const out = [];
  for (const path of paths.filter((p) => there.has(p))) out.push({ path, ...(await score(path, git(WORK, "show", `${rev}:${path}`), purpose)) });
  return out;
}
const meanScore = (scores) => mean(scores.filter((s) => s.status === "scored").map((s) => s.score)) ?? "";

// ---- agent sessions ----

/** Claude Code keeps notes per working folder; a cleanup's must not reach the task's session. Any
 *  note a session left is moved into the run's folder before the next session starts. */
function moveAgentMemory(out, label) {
  const memory = join(homedir(), ".claude", "projects", WORK.replaceAll(/[^A-Za-z0-9]/g, "-"), "memory");
  if (!existsSync(memory) || !readdirSync(memory).length) return 0;
  cpSync(memory, join(out, `memory-${label}`), { recursive: true });
  rmSync(memory, { recursive: true, force: true });
  return 1;
}

/** A session with up to MAX_RERUNS re-runs after a harness error, each on a fresh `start()` state. */
function session(prompt, spec, out, prefix, start, label) {
  for (let attempts = 1; ; attempts++) {
    const state = start();
    moveAgentMemory(out, `before-${prefix}${attempts}`);
    const a = agent(prompt, WORK, spec);
    stopLeftovers(); // a command the session left running must not touch the tree or the next run
    writeFileSync(join(out, `${prefix}stream-${attempts}.jsonl`), a.stream);
    if (a.stderr) writeFileSync(join(out, `${prefix}stderr-${attempts}.txt`), a.stderr);
    const memory = moveAgentMemory(out, `after-${prefix}${attempts}`);
    const bad = harnessError(a);
    if (!bad || attempts > MAX_RERUNS) return { a, attempts, state, memory, status: a.timedOut ? "timeout" : bad ? "error" : "ok" };
    log(label, `harness error (exit ${a.exitCode}), re-run ${attempts}`);
  }
}

function costOf(stream) {
  try { return runCost(stream); } catch { return {}; }
}

const sumOf = (counts, k) => Object.values(counts).reduce((s, c) => s + c[k], 0);

/** Writes the bytes of `rev:path` of the work tree under `root`. */
function copyOut(rev, path, root) {
  const target = join(root, path);
  mkdirSync(dirname(target), { recursive: true });
  writeFileSync(target, execFileSync("git", ["show", `${rev}:${path}`], { cwd: WORK, maxBuffer: 1 << 30 }));
}

// ---- the cleanup (C and E) ----

/** Runs the cleanup of arm C or E from the base. Returns { status, cells, patch, notes }: status is
 *  "" when there is a cleaned state, else one of the four cleanup statuses; patch is the kept change. */
async function cleanup(t, arm, spec, baseState, out) {
  const cells = {};
  const notes = {};
  const done = (status, patch = null) => ({ status, cells, patch, notes });
  let rev = baseState();

  let files = words(t.targets);
  if (arm === "E") {
    const scored = await scoresAt(words(t.neighbours), rev, `${t.task}-neighbours`);
    files = lowestScored(scored);
    notes.neighbour_scores = Object.fromEntries(scored.map((s) => [s.path, s.status === "scored" ? s.score : s.status]));
  }
  cells.cleanup_files = files.join(" ");
  const named = arm === "E" && files.length ? JSON.parse(execFileSync("python3", [join(HERE, "s1_tasks.py"), "named", cloneOf(t.repo), t.base, ...files], { encoding: "utf8" })) : {};
  // Amendment 1: a neighbour's test file that does not pass on the base is left out, and recorded.
  const guards = words(t.guard_tests);
  const extra = listedTests([], named).filter((p) => !guards.includes(p));
  const failing = extra.filter((p) => !testsPass(spec, [p], WORK).ok);
  if (extra.length) rev = baseState(); // the tests may have left files
  const tests = listedTests(guards, { extra: extra.filter((p) => !failing.includes(p)) });
  Object.assign(notes, { listed_tests: tests, named_tests_left_out: failing });

  const before = await scoresAt(files, rev, `${t.task}-${arm}-cleanup-start`);
  cells.cleanup_score_start = meanScore(before);
  const perFile = files.length ? await analyzerFiles(WORK, files) : {};
  const recs = before.filter((r) => r.status === "scored")
    .map((r) => ({ path: r.path, status: "scored", score: r.score, lines: r.lines, criteria: r.criteria, issues: perFile[r.path]?.issues ?? [], castLines: r.castLines }));
  const { fixPrompt } = await appModules();
  const fix = recs.length ? fixPrompt(recs, "lowest") : null;
  if (!fix) return done("cleanup_no_prompt");
  const prompt = `${fix}\n\n${r6Footer(tests, !!spec.typecheck)}`;
  writeFileSync(join(out, "cleanup-prompt.txt"), prompt);
  // Whether the listed tests, run together, pass before the cleanup. Where they do not, the checks
  // after it run them one file at a time (Amendment 5).
  notes.listed_tests_ok_before = testsPass(spec, tests, WORK).ok ? 1 : 0;

  const s = session(prompt, spec, out, "cleanup-", baseState, `${t.task} ${arm} cleanup`);
  rev = s.state;
  notes.cleanup_attempts = s.attempts;
  notes.cleanup_memory = s.memory;
  notes.cleanup_buns_seen = bunsSeen(s.a.stream);
  const cost = costOf(s.a.stream);
  const { denied_calls, ended_blocked } = denials(s.a.stream);
  Object.assign(cells, { cleanup_cost_usd: cost.costUsd ?? "", cleanup_seconds: s.a.seconds, cleanup_turns: cost.turns ?? "", cleanup_denied_calls: denied_calls, cleanup_ended_blocked: ended_blocked });

  git(WORK, "add", "-A");
  const changes = nameStatusZ(git(WORK, "diff", "--cached", "--name-status", "-z", "--no-renames", rev));
  const { kept, tests: testSide, edited, other } = splitCleanup(changes, changes.length ? py("side", ...changes.map((c) => c.path)) : {});
  cells.cleanup_tests_edited = edited.length;
  notes.cleanup_tests_put_back = testSide.map((c) => `${c.status} ${c.path}`);
  notes.cleanup_other_put_back = other.map((c) => `${c.status} ${c.path}`);
  // Amendment 4: of a package.json the change to `imports` is kept, the rest goes back to the base.
  const manifests = [];
  for (const c of other.filter((x) => x.status === "M" && /(^|\/)package\.json$/.test(x.path))) {
    const text = keepImports(git(WORK, "show", `${rev}:${c.path}`), git(WORK, "show", `:${c.path}`));
    if (text === null) continue;
    safeWrite(WORK, c.path, text);
    git(WORK, "add", "--", c.path);
    manifests.push(c.path);
  }
  notes.cleanup_imports_kept = manifests.length;
  notes.cleanup_imports_kept_in = manifests;
  const keptPaths = [...kept.map((c) => c.path), ...manifests];
  const diff = (...flags) => git(WORK, "--literal-pathspecs", "diff", "--cached", "--no-renames", ...flags, rev, "--", ...keptPaths);
  const patch = keptPaths.length ? diff("--binary") : "";
  writeFileSync(join(out, "cleanup.patch"), patch);
  const counts = keptPaths.length ? numstat(diff("--numstat")) : {};
  Object.assign(cells, { cleanup_added: sumOf(counts, "added"), cleanup_deleted: sumOf(counts, "deleted") });
  if (s.status !== "ok") { notes.cleanup_end = s.status; return done("cleanup_error"); }
  if (!patch) return done("cleanup_empty");

  Object.assign(cells, await checkCleaned(spec, notes, baseState, out, (rev) => scoresAt(files, rev, `${t.task}-${arm}-cleanup-after`)));
  return done(invalid(cells) ? "cleanup_invalid" : "", join(out, "cleanup.patch"));
}

const invalid = (cells) => cells.cleanup_guard_ok === 0 || cells.cleanup_typecheck_ok === 0;

/** The cleaned state, built fresh from the base and the kept change, and its checks as cells. */
async function checkCleaned(spec, notes, baseState, out, scores) {
  baseState();
  applyPatch(join(out, "cleanup.patch"));
  const cleaned = commitAll(WORK, "cleanup");
  const cells = scores ? { cleanup_score_after: meanScore(await scores(cleaned)) } : {};
  const apart = notes.listed_tests_ok_before === 0;
  notes.cleanup_checked_apart = apart ? 1 : 0;
  const guard = testsPass(spec, notes.listed_tests, WORK, apart);
  writeFileSync(join(out, "cleanup-tests.log"), guard.out);
  cells.cleanup_guard_ok = guard.ok ? 1 : 0;
  cells.cleanup_typecheck_ok = typecheck(spec, WORK, join(out, "cleanup-typecheck.log"));
  return cells;
}

/** Amendment 5: a finished row whose cleanup was failed by a test run that failed before it as well.
 *  Its kept change is checked again; the row as it was goes into its notes, its logs are kept. */
async function cleanupAgain(spec, was, notes, baseState, out) {
  notes.before_amendment_5 ??= was;
  for (const name of ["tests", "typecheck"]) {
    const [log, kept] = [`cleanup-${name}.log`, `cleanup-${name}-before-amendment-5.log`].map((f) => join(out, f));
    if (existsSync(log) && !existsSync(kept)) renameSync(log, kept);
  }
  const cells = { ...was, ...(await checkCleaned(spec, notes, baseState, out)) };
  return { status: invalid(cells) ? "cleanup_invalid" : "", cells, patch: join(out, "cleanup.patch"), notes };
}

const applyPatch = (path) => execFileSync("git", ["apply", "--whitespace=nowarn", path], { cwd: WORK, maxBuffer: 1 << 30 });

// ---- one row: task and arm ----

/** `earlier`, { row, notes } of a finished row, checks its kept cleanup again (Amendment 5). */
async function runOne(t, arm, seq, out, earlier = null) {
  const spec = specOf(t.repo, t.base);
  const inst = install(t.repo, t.base, spec);
  if (!inst.ok) throw new Error(`install failed for ${t.repo} ${t.base}`);
  // A row cut off before it was recorded starts over; what it left is kept beside it.
  if (!earlier && existsSync(out)) renameSync(out, `${out}.interrupted-${Date.now()}`);
  ensure(out);
  await requireEngine();

  const docsKey = `s1-${t.task}`;
  const docsRoot = join(DATA, "docs", docsKey);
  if (!existsSync(docsRoot)) { ensure(docsRoot); py("docs", cloneOf(t.repo), t.repo, t.base, docsRoot); }
  const docs = existsSync(join(docsRoot, "with")) ? docsOverlay(docsKey, "with") : {}; // no file differs from the tree
  const { tests, laid } = taskFiles(py("files", cloneOf(t.repo), t.commit));
  const laidData = laidOverlay(t.repo, t.commit, laid);
  const prompt = taskPrompt(py("message", cloneOf(t.repo), t.commit), tests);
  writeFileSync(join(out, "task-prompt.txt"), prompt);

  const baseState = () => {
    snapshot(t.repo, t.base, WORK, inst, { ...docs, ...NO_REPO_SETTINGS }, true);
    return git(WORK, "rev-parse", "HEAD").trim();
  };
  const row = { ...Object.fromEntries(RUN_COLUMNS.map((c) => [c, ""])), seq, task: t.task, arm };
  let notes = {};
  const finish = () => (writeFileSync(join(out, "notes.json"), JSON.stringify(notes, null, 2) + "\n"), row);

  let patch = null;
  if (arm !== "N") {
    const c = earlier ? await cleanupAgain(spec, earlier.row, earlier.notes, baseState, out) : await cleanup(t, arm, spec, baseState, out);
    Object.assign(row, c.cells);
    notes = c.notes;
    if (c.status) { row.status = c.status; return finish(); }
    patch = c.patch;
  }

  const taskStart = () => {
    baseState();
    if (patch) applyPatch(patch);
    // The settings files go last and again: the kept change must not bring one back for the next session.
    for (const [path, data] of Object.entries({ ...laidData, ...NO_REPO_SETTINGS })) safeWrite(WORK, path, data);
    return commitAll(WORK, "task start");
  };
  let start = taskStart();
  const targets = words(t.targets);
  row.start_tests_fail = testsPass(spec, tests, WORK).ok ? 0 : 1;
  row.target_score_start = meanScore(await scoresAt(targets, start, `${t.task}-${arm}-start`));

  const s = session(prompt, spec, out, "", taskStart, `${t.task} ${arm}`);
  start = s.state;
  notes.memory = s.memory;
  notes.buns_seen = bunsSeen(s.a.stream);
  Object.assign(row, { status: s.status, attempts: s.attempts, seconds: s.a.seconds });
  const cost = costOf(s.a.stream);
  Object.assign(row, { cost_usd: cost.costUsd ?? "", input_tokens: cost.inputTokens ?? "", output_tokens: cost.outputTokens ?? "", turns: cost.turns ?? "", ...denials(s.a.stream) });
  row.failed_test_runs = failedTestRuns(s.a.stream, tests, spec.test);

  // Laid files the agent changed, read from the index (never through a link), then put back.
  git(WORK, "add", "-A");
  const laidPaths = laid.map((f) => f.path);
  const touched = nameStatusZ(git(WORK, "diff", "--cached", "--name-status", "-z", "--no-renames", start)).map((c) => c.path);
  row.tests_edited = laidPaths.filter((p) => touched.includes(p)).length;
  for (const [path, data] of Object.entries(laidData)) safeWrite(WORK, path, data);
  git(WORK, "add", "-A");

  const changes = codeChanges(git(WORK, "diff", "--cached", "--name-status", "--no-renames", start), laidPaths);
  const paths = changes.map((c) => c.path);
  const diff = (...flags) => git(WORK, "--literal-pathspecs", "diff", "--cached", "--no-renames", ...flags, start, "--", ...paths);
  writeFileSync(join(out, "task.patch"), paths.length ? diff() : "");
  const counts = paths.length ? numstat(diff("--numstat")) : {};
  Object.assign(row, { changed_files: changes.length, added_lines: sumOf(counts, "added"), deleted_lines: sumOf(counts, "deleted") });
  const sides = paths.length ? py("side", ...paths) : {};
  for (const c of changes.filter((x) => sides[x.path] === "source")) {
    if (c.status !== "A") copyOut(start, c.path, join(out, "files", "start"));
    if (c.status !== "D") copyOut("", c.path, join(out, "files", "end"));
  }
  row.target_score_after = meanScore(await scoresAt(targets, "", `${t.task}-${arm}-after`));
  const apart = notes.listed_tests_ok_before === 0; // Amendment 5, point 4
  if (arm !== "N") notes.task_tests_checked_apart = apart ? 1 : 0;
  const ran = testsPass(spec, tests, WORK, apart);
  writeFileSync(join(out, "task-tests.log"), ran.out);
  row.tests_ok = ran.ok ? 1 : 0;
  row.typecheck_ok = typecheck(spec, WORK, join(out, "task-typecheck.log"));
  return finish();
}

// ---- smoke and main runs ----

/** s1-setup.json, written once, when the smoke runs start; later runs must find the same commits. */
function setup() {
  const path = join(HERE, "s1-setup.json");
  const head = (dir) => {
    if (git(dir, "status", "--porcelain", "--untracked-files=no").trim()) throw new Error(`${dir} has changes`);
    return git(dir, "rev-parse", "HEAD").trim();
  };
  const commits = { mergegrade_app: head(APP), mergegrade_analyzer: head(ANALYZER) };
  if (existsSync(path)) {
    const was = JSON.parse(readFileSync(path, "utf8"));
    for (const k of Object.keys(commits)) if (was[k] !== commits[k]) throw new Error(`${k} is at ${commits[k]}, not ${was[k]}`);
    return;
  }
  const info = {
    date: new Date().toISOString(), engine: "http://127.0.0.1:8787 (local wrangler dev, research score, noCache)", engine_cap_usd: ENGINE_CAP, ...commits,
    model: MODEL, agent_timeout_minutes: AGENT_MS / 60000, max_reruns: MAX_RERUNS,
    node: process.version, claude_code: versionOf("claude", ["--version"]), bun: versionOf("bun", ["--version"]), bun_archon: versionOf(join(BUN_ARCHON, "bun"), ["--version"]), npm: versionOf("npm", ["--version"]),
    yarn_actual: "the work tree's own .yarn/releases file, through ~/r5-data/tools/yarn/yarn",
  };
  writeFileSync(path, JSON.stringify(info, null, 2) + "\n");
}

const RUNS = join(DATA, "s1-runs.jsonl");
const writeCsv = () => writeFileSync(join(HERE, "s1-runs.csv"), toCsv(readJsonl(RUNS), RUN_COLUMNS));
const brief = (r) => `${r.status} cleanup +${r.cleanup_added}/-${r.cleanup_deleted} $${r.cleanup_cost_usd} task tests=${r.tests_ok} types=${r.typecheck_ok} +${r.added_lines}/-${r.deleted_lines} ${r.seconds}s $${r.cost_usd}`;

async function run() {
  setup();
  const tasks = new Map(readCsv("s1-tasks.csv").map((t) => [t.task, t]));
  const done = new Set(readJsonl(RUNS).map((r) => `${r.task}:${r.arm}`));
  for (const s of readCsv("s1-schedule.csv")) {
    if (done.has(`${s.task}:${s.arm}`)) continue;
    trimCache();
    diskGuard();
    log(`run ${s.seq} ${s.task} ${s.arm} start`);
    const row = await runOne(tasks.get(s.task), s.arm, Number(s.seq), join(DATA, "s1-runs", `${s.task}-${s.arm}`));
    appendFileSync(RUNS, JSON.stringify(row) + "\n");
    writeCsv();
    log(`run ${s.seq} ${s.task} ${s.arm} ${brief(row)}`);
  }
}

/** Amendment 5, point 3: after the other rows, each finished row it touches is checked again and, if
 *  its cleaned state is valid, gets its task run. The row then moves to the end of the file. */
async function amend5() {
  setup();
  const rows = readJsonl(RUNS);
  if (rows.length !== readCsv("s1-schedule.csv").length) throw new Error(`${rows.length} rows: the other rows come first`);
  const tasks = new Map(readCsv("s1-tasks.csv").map((t) => [t.task, t]));
  const outOf = (r) => join(DATA, "s1-runs", `${r.task}-${r.arm}`);
  const notesOf = (r) => { const p = join(outOf(r), "notes.json"); return existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : {}; };
  for (const was of rows.filter((r) => amend5Due(r, notesOf(r)))) {
    diskGuard();
    log(`amendment 5 ${was.task} ${was.arm} start`);
    const row = await runOne(tasks.get(was.task), was.arm, was.seq, outOf(was), { row: was, notes: notesOf(was) });
    const all = [...readJsonl(RUNS).filter((r) => r.task !== row.task || r.arm !== row.arm), row];
    cpSync(RUNS, join(DATA, `s1-runs-before-amendment-5-${row.task}-${row.arm}.jsonl`));
    writeFileSync(`${RUNS}.new`, all.map((r) => JSON.stringify(r) + "\n").join(""));
    renameSync(`${RUNS}.new`, RUNS);
    writeCsv();
    log(`amendment 5 ${row.task} ${row.arm} ${brief(row)}`);
  }
}

async function smoke() {
  const taken = new Set(readCsv("s1-tasks.csv").map((t) => t.candidate));
  const passed = new Set(readCsv(CHECKS).filter((r) => r.status === "passed").map((r) => r.candidate));
  const c = readCsv("s1-task-candidates.csv").find((x) => passed.has(x.candidate) && !taken.has(x.candidate));
  if (!c) throw new Error("no passed candidate outside the tasks: run checkone first");
  setup();
  const path = join(DATA, "s1-smoke.jsonl");
  const done = new Set(readJsonl(path).map((r) => r.arm));
  for (const arm of ["N", "C", "E"]) {
    if (done.has(arm)) continue;
    diskGuard();
    log(`smoke ${c.candidate} ${arm} start`);
    const row = await runOne({ ...c, task: `smoke-${c.candidate}` }, arm, 0, join(DATA, "s1-smoke", `${c.candidate}-${arm}`));
    appendFileSync(path, JSON.stringify(row) + "\n");
    log("smoke", arm, JSON.stringify(row));
  }
}

// What S2's run script (s2-run.mjs) uses unchanged.
export { BUN_ARCHON, WORK, applyPatch, checkCleaned, copyOut, costOf, install, invalid, meanScore, session, specOf, sumOf, testsPass, trimCache, typecheck };

const [step, arg, ...more] = process.argv.slice(2);
if (import.meta.url !== `file://${process.argv[1]}`) { /* imported */ }
else if (step === "check" && arg) check(arg);
else if (step === "checkone" && arg) checkNext(arg);
else if (step === "recheck" && arg) recheck([arg, ...more]);
else if (step === "smoke") await smoke();
else if (step === "run") await run();
else if (step === "amend5") await amend5();
else if (step === "csv") writeCsv();
else {
  console.error("usage: node s1-run.mjs check <repo> | checkone <repo> | recheck <candidate> … | smoke | run | amend5 | csv");
  process.exit(2);
}
