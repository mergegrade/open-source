// S2 on the Mac mini (PREREGISTRATION-S2.md): S1's tasks after a cleanup asked for by a plain
// instruction (G, GT), and S1's arms N and C again for the day check (N2, C2). The procedure is
// s1-run.mjs's, whose parts are imported; `cleanup` and `runOne` here are its functions of the same
// names without arm E and Amendment 5's re-check, and with S2's own files. No S1 file is written:
// S1's scores are read (a text scored once is not scored again), new ones go to s2-scores.jsonl.
//
//   INTERNAL_TOKEN=… node s2-run.mjs smoke      G and GT on the candidate of S1's smoke runs (→ ~/r5-data/s2-smoke)
//   INTERNAL_TOKEN=… node s2-run.mjs run day    the rows of a block of s2-schedule.csv in order (resumable)
//   INTERNAL_TOKEN=… node s2-run.mjs run main
//   node s2-run.mjs setup                       compare the set-up with s1-setup.json and write s2-setup.json
//   node s2-run.mjs csv                         rewrite s2-runs.csv from the jsonl file
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import {
  AGENT_MS, DATA, HERE, MAX_RERUNS, MODEL, NO_REPO_SETTINGS, cloneOf, diskGuard, docsOverlay, ensure, git, laidOverlay, log, py, readCsv, readJsonl,
  requireEngine, safeWrite, scoreLocal, snapshot,
} from "./r5-run.mjs";
import { ANALYZER, APP, analyzerFiles, appModules, commitAll, versionOf } from "./r6-run.mjs";
import { codeChanges, numstat, taskFiles, taskPrompt, toCsv } from "./r5-lib.mjs";
import { denials, r6Footer } from "./r6-lib.mjs";
import { bunsSeen, failedTestRuns, keepImports, listedTests, nameStatusZ, RUN_COLUMNS, splitCleanup, words } from "./s1-lib.mjs";
import {
  BUN_ARCHON, WORK, applyPatch, checkCleaned, copyOut, costOf, install, invalid, meanScore, session, specOf, sumOf, testsPass, trimCache, typecheck,
} from "./s1-run.mjs";
import { PLAIN, agentCost, plainPrompt, promptedFiles, setupDifferences } from "./s2-lib.mjs";

const ENGINE_CAP = 5;
const COST_STOP = 80;
const RUNS = join(DATA, "s2-runs.jsonl");
const SMOKE = join(DATA, "s2-smoke.jsonl");

// ---- scores ----

const LEDGER = join(DATA, "s2-engine.jsonl");
const SCORE_CACHE = join(DATA, "s2-scores.jsonl");
const scoreCache = new Map([...readJsonl(join(DATA, "s1-scores.jsonl")), ...readJsonl(SCORE_CACHE)].map((r) => [r.key, r.result]));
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

// ---- the cleanup (G, GT and C2) ----

/** C2's prompt, made as S1 made C's. `null` when the engine scored no file. */
async function fixPromptOf(files, before, footer) {
  const perFile = await analyzerFiles(WORK, files);
  const recs = before.filter((r) => r.status === "scored")
    .map((r) => ({ path: r.path, status: "scored", score: r.score, lines: r.lines, criteria: r.criteria, issues: perFile[r.path]?.issues ?? [], castLines: r.castLines }));
  const { fixPrompt } = await appModules();
  const fix = recs.length ? fixPrompt(recs, "lowest") : null;
  return fix && `${fix}\n\n${footer}`;
}

/** { status, cells, patch, notes } of one cleanup from the base, as in s1-run.mjs. */
async function cleanup(t, arm, spec, baseState, out, cRun) {
  const cells = {};
  const notes = {};
  const done = (status, patch = null) => ({ status, cells, patch, notes });
  let rev = baseState();

  const targets = words(t.targets);
  const files = PLAIN[arm] ? promptedFiles(targets, readFileSync(join(cRun, "cleanup-prompt.txt"), "utf8")) : targets;
  if (!files.length) throw new Error(`${t.task}: C's prompt names no target`);
  notes.targets_left_out = targets.filter((p) => !files.includes(p));
  cells.cleanup_files = files.join(" ");
  const tests = listedTests(words(t.guard_tests));
  Object.assign(notes, { listed_tests: tests, named_tests_left_out: [] });

  const before = await scoresAt(files, rev, `${t.task}-${arm}-cleanup-start`);
  cells.cleanup_score_start = meanScore(before);
  const footer = r6Footer(tests, !!spec.typecheck);
  const prompt = PLAIN[arm] ? plainPrompt(arm, files, footer) : await fixPromptOf(files, before, footer);
  if (!prompt) return done("cleanup_no_prompt");
  writeFileSync(join(out, "cleanup-prompt.txt"), prompt);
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
  // S1's Amendment 4: of a package.json the change to `imports` is kept, the rest goes back to the base.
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

// ---- one row: task and arm ----

/** `cRun` is the folder of S1's arm C run of the same task. */
async function runOne(t, arm, seq, out, cRun) {
  const spec = specOf(t.repo, t.base);
  const inst = install(t.repo, t.base, spec);
  if (!inst.ok) throw new Error(`install failed for ${t.repo} ${t.base}`);
  // A row cut off before it was recorded starts over; what it left is kept beside it.
  if (existsSync(out)) renameSync(out, `${out}.interrupted-${Date.now()}`);
  ensure(out);
  await requireEngine();

  const docsKey = `s1-${t.task}`; // the documents S1 wrote out for the task
  const docsRoot = join(DATA, "docs", docsKey);
  if (!existsSync(docsRoot)) throw new Error(`${docsRoot} is missing`);
  const docs = existsSync(join(docsRoot, "with")) ? docsOverlay(docsKey, "with") : {}; // no file differs from the tree
  const { tests, laid } = taskFiles(py("files", cloneOf(t.repo), t.commit));
  const laidData = laidOverlay(t.repo, t.commit, laid);
  const prompt = taskPrompt(py("message", cloneOf(t.repo), t.commit), tests);
  if (prompt !== readFileSync(join(cRun, "task-prompt.txt"), "utf8")) throw new Error(`${t.task}: the task prompt is not S1's`);
  writeFileSync(join(out, "task-prompt.txt"), prompt);

  const baseState = () => {
    snapshot(t.repo, t.base, WORK, inst, { ...docs, ...NO_REPO_SETTINGS }, true);
    return git(WORK, "rev-parse", "HEAD").trim();
  };
  const row = { ...Object.fromEntries(RUN_COLUMNS.map((c) => [c, ""])), seq, task: t.task, arm };
  let notes = {};
  const finish = () => (writeFileSync(join(out, "notes.json"), JSON.stringify(notes, null, 2) + "\n"), row);

  let patch = null;
  if (arm !== "N2") {
    const c = await cleanup(t, arm, spec, baseState, out, cRun);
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
  const apart = notes.listed_tests_ok_before === 0; // S1's Amendment 5, point 4
  if (arm !== "N2") notes.task_tests_checked_apart = apart ? 1 : 0;
  const ran = testsPass(spec, tests, WORK, apart);
  writeFileSync(join(out, "task-tests.log"), ran.out);
  row.tests_ok = ran.ok ? 1 : 0;
  row.typecheck_ok = typecheck(spec, WORK, join(out, "task-typecheck.log"));
  return finish();
}

// ---- set-up, stops, smoke and blocks ----

/** The set-up now must be S1's: any difference stops the script. Written once to s2-setup.json. */
function setup() {
  const head = (dir) => {
    if (git(dir, "status", "--porcelain", "--untracked-files=no").trim()) throw new Error(`${dir} has changes`);
    return git(dir, "rev-parse", "HEAD").trim();
  };
  const was = JSON.parse(readFileSync(join(HERE, "s1-setup.json"), "utf8"));
  const now = {
    date: new Date().toISOString(), engine: "http://127.0.0.1:8787 (local wrangler dev, research score, noCache)", engine_cap_usd: ENGINE_CAP, mergegrade_app: head(APP), mergegrade_analyzer: head(ANALYZER),
    model: MODEL, agent_timeout_minutes: AGENT_MS / 60000, max_reruns: MAX_RERUNS,
    node: process.version, claude_code: versionOf("claude", ["--version"]), bun: versionOf("bun", ["--version"]), bun_archon: versionOf(join(BUN_ARCHON, "bun"), ["--version"]), npm: versionOf("npm", ["--version"]),
    yarn_actual: "the work tree's own .yarn/releases file, through ~/r5-data/tools/yarn/yarn",
  };
  const differ = setupDifferences(was, now);
  if (differ.length) throw new Error(`the set-up is not S1's: ${differ.join("; ")}`);
  const path = join(HERE, "s2-setup.json");
  if (!existsSync(path)) writeFileSync(path, JSON.stringify(now, null, 2) + "\n");
}

/** Before every row: set-up, cost, disk. */
function mayStart() {
  setup();
  const spent = agentCost([...readJsonl(SMOKE), ...readJsonl(RUNS)]);
  if (spent >= COST_STOP) throw new Error(`stop: agent cost US$${spent.toFixed(2)} of ${COST_STOP}`);
  trimCache();
  diskGuard();
  return spent;
}

const writeCsv = () => writeFileSync(join(HERE, "s2-runs.csv"), toCsv(readJsonl(RUNS), RUN_COLUMNS));
const brief = (r) => `${r.status} cleanup +${r.cleanup_added}/-${r.cleanup_deleted} $${r.cleanup_cost_usd} task tests=${r.tests_ok} types=${r.typecheck_ok} +${r.added_lines}/-${r.deleted_lines} ${r.seconds}s $${r.cost_usd}`;

async function run(block) {
  const tasks = new Map(readCsv("s1-tasks.csv").map((t) => [t.task, t]));
  const done = new Set(readJsonl(RUNS).map((r) => `${r.task}:${r.arm}`));
  for (const s of readCsv("s2-schedule.csv").filter((x) => x.block === block)) {
    if (done.has(`${s.task}:${s.arm}`)) continue;
    const spent = mayStart();
    log(`run ${s.seq} ${s.task} ${s.arm} start ($${spent.toFixed(2)} so far)`);
    const row = await runOne(tasks.get(s.task), s.arm, Number(s.seq), join(DATA, "s2-runs", `${s.task}-${s.arm}`), join(DATA, "s1-runs", `${s.task}-C`));
    appendFileSync(RUNS, JSON.stringify(row) + "\n");
    writeCsv();
    log(`run ${s.seq} ${s.task} ${s.arm} ${brief(row)}`);
  }
  log(`block ${block} finished`);
}

async function smoke() {
  const name = readJsonl(join(DATA, "s1-smoke.jsonl"))[0].task; // "smoke-<candidate>"
  const c = readCsv("s1-task-candidates.csv").find((x) => `smoke-${x.candidate}` === name);
  const done = new Set(readJsonl(SMOKE).map((r) => r.arm));
  for (const arm of ["G", "GT"]) {
    if (done.has(arm)) continue;
    mayStart();
    log(`smoke ${c.candidate} ${arm} start`);
    const row = await runOne({ ...c, task: name }, arm, 0, join(DATA, "s2-smoke", `${c.candidate}-${arm}`), join(DATA, "s1-smoke", `${c.candidate}-C`));
    appendFileSync(SMOKE, JSON.stringify(row) + "\n");
    log("smoke", arm, JSON.stringify(row));
  }
}

const [step, arg] = process.argv.slice(2);
if (step === "smoke") await smoke();
else if (step === "run" && ["day", "main"].includes(arg)) await run(arg);
else if (step === "setup") setup();
else if (step === "csv") writeCsv();
else {
  console.error("usage: node s2-run.mjs setup | smoke | run day|main | csv");
  process.exit(2);
}
