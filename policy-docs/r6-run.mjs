// R6 on the Mac mini (PREREGISTRATION-R6.md): one second turn on an R5 end state, under arm F (the
// product's fix prompt, rules deleted), S (a generic instruction, rules deleted) or RF (the fix
// prompt, rules kept). Builds on r5-run.mjs (start state, install, agent, measures) and W4's record
// for fixPrompt (grader-validity: engine score and criteria, analyzer findings). Everything with
// outside code, prompts or agent output stays in R5_DATA (~/r5-data).
//
//   INTERNAL_TOKEN=… node r6-run.mjs smoke      an F and an S turn on R5's smoke candidate (→ r6-smoke.jsonl)
//   INTERNAL_TOKEN=… node r6-run.mjs run        the 90 rows of r6-schedule.csv in order (resumable)
//   node r6-run.mjs csv                         rewrite r6-runs.csv and r6-pr-rule.csv from the jsonl files
import { createHash } from "node:crypto";
import { appendFileSync, copyFileSync, existsSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { join } from "node:path";
import {
  AGENT_MS, CHECK_MS, DATA, HERE, MAX_RERUNS, MODEL, NO_REPO_SETTINGS, TYPECHECK_MS, agent, cloneOf, diskGuard, docsOverlay, ensure, git,
  harnessError, installFor, laidOverlay, log, py, readCsv, readJsonl, repos, requireEngine, safeWrite, scoreLocal, sh, slug, snapshot,
} from "./r5-run.mjs";
import { codeChanges, numstat, scoredPaths, taskFiles, toCsv } from "./r5-lib.mjs";
import { r6Footer, R6_RUN_COLUMNS, PR_RULE_COLUMNS, S_FIRST_LINE, condOf, denials, mean } from "./r6-lib.mjs";
import { runCost } from "../agent-pairs/x1.mjs";
// Imported after r5-run.mjs, which reads INTERNAL_TOKEN first; h15-io.mjs then removes it from the
// environment, so the agent and the test commands never inherit it.
import { analyzerFiles, appModules, APP, ANALYZER } from "../grader-validity/h15-io.mjs";

const ENGINE_CAP = 1.5;
const ENGINE_LEDGER = join(DATA, "r6-engine.jsonl");
const GIT_ENV = { ...process.env, GIT_AUTHOR_NAME: "r6", GIT_AUTHOR_EMAIL: "r6@example.invalid", GIT_COMMITTER_NAME: "r6", GIT_COMMITTER_EMAIL: "r6@example.invalid" };
const commitAll = (dir, msg) => {
  execFileSync("git", ["add", "-A"], { cwd: dir, maxBuffer: 1 << 30 });
  execFileSync("git", ["commit", "-q", "--no-verify", "--allow-empty", "-m", msg], { cwd: dir, env: GIT_ENV, maxBuffer: 1 << 30 });
  return git(dir, "rev-parse", "HEAD").trim();
};

// ---- scores (local engine; a text scored once is not scored again) ----

const SCORE_CACHE = join(DATA, "r6-scores.jsonl");
const scoreCache = new Map(readJsonl(SCORE_CACHE).map((r) => [r.key, r.result]));
async function score(path, source, purpose) {
  const key = createHash("sha256").update(`${path}\0${source}`).digest("hex");
  if (scoreCache.has(key)) return scoreCache.get(key);
  const r = await scoreLocal(path, source, purpose, { ledgerPath: ENGINE_LEDGER, cap: ENGINE_CAP });
  const result = { status: r.status, score: r.score, criteria: r.criteria, castLines: r.castLines ?? [], lines: r.lines };
  scoreCache.set(key, result);
  appendFileSync(SCORE_CACHE, JSON.stringify({ key, path, result }) + "\n");
  return result;
}

// ---- the start state of a second turn ----

/** R5's start state for the task and condition, committed ("r5 start"), with the first run's
 *  diff.patch applied and committed ("first run"). Returns { r5start, first }. */
function startState(t, condition, install, work, firstDir) {
  const { laid } = taskFiles(py("files", cloneOf(t.repo), t.commit));
  snapshot(t.repo, t.base, work, install, { ...laidOverlay(t.repo, t.commit, laid), ...docsOverlay(t.task, condition), ...NO_REPO_SETTINGS }, true);
  const r5start = git(work, "rev-parse", "HEAD").trim();
  const patch = join(firstDir, "diff.patch");
  if (readFileSync(patch, "utf8").trim()) execFileSync("git", ["apply", "--whitespace=nowarn", patch], { cwd: work });
  const first = commitAll(work, "first run");
  return { r5start, first, laid };
}

/** The non-test source files the first run changed, at most 3, most added lines first (R5's scoredPaths). */
function targetsOf(work, r5start, first, laid) {
  const changes = codeChanges(git(work, "diff", "--name-status", "--no-renames", r5start, first), laid.map((f) => f.path));
  if (!changes.length) return [];
  const counts = numstat(git(work, "diff", "--numstat", "--no-renames", r5start, first, "--", ...changes.map((c) => c.path)));
  return scoredPaths(changes, counts, py("side", ...changes.map((c) => c.path)));
}

/** fixPrompt's records for the targets at commit `rev` of the tree: engine score and criteria,
 *  analyzer findings (W4 Amendment 1). `base` is added when given (for the "pr" count). */
async function records(work, rev, targets, purpose, baseScores = null) {
  const perFile = await analyzerFiles(work, targets);
  const out = [];
  for (const path of targets) {
    const r = await score(path, git(work, "show", `${rev}:${path}`), purpose);
    if (r.status !== "scored") continue;
    const rec = { path, status: "scored", score: r.score, lines: r.lines, criteria: r.criteria, issues: perFile[path]?.issues ?? [], castLines: r.castLines };
    if (baseScores) rec.base = baseScores[path];
    out.push(rec);
  }
  return out;
}

/** One r6-pr-rule.csv row per task and condition: would the product, as shipped ("pr", no gate),
 *  have said anything about this first run's changes? */
async function prRule(t, condition, work, first, targets, recs) {
  const rows = readJsonl(join(DATA, "r6-pr-rule.jsonl"));
  if (rows.some((r) => r.task === t.task && r.condition === condition)) return;
  const baseScores = {};
  for (const path of targets) {
    let text = null;
    try { text = git(cloneOf(t.repo), "show", `${t.base}:${path}`); } catch { /* new file */ }
    baseScores[path] = text == null ? null : ((await score(path, text, `${t.task}-base`)).score ?? null);
  }
  const { fixPrompt } = await appModules();
  const withBase = recs.map((r) => ({ ...r, base: baseScores[r.path] }));
  const row = {
    task: t.task, condition, target_files: targets.length,
    new_files: targets.filter((p) => baseScores[p] == null).length,
    dropped_files: withBase.filter((r) => typeof r.base === "number" && r.score - r.base <= -1).length,
    prompt: withBase.length && fixPrompt(withBase, "pr") ? 1 : 0,
  };
  if (t.task !== "smoke") appendFileSync(join(DATA, "r6-pr-rule.jsonl"), JSON.stringify(row) + "\n");
}

// ---- one second turn ----

async function runOne(t, arm, seq, out, firstDir) {
  const spec = repos()[t.repo];
  const condition = condOf(arm);
  const tests = t.test_paths.split(" ").filter(Boolean);
  const install = installFor(t.repo, t.base, spec);
  if (!install.ok) throw new Error(`install failed for ${t.repo} ${t.base}`);
  ensure(out);
  const work = join(DATA, "work", "r6");
  await requireEngine();

  let s = startState(t, condition, install, work, firstDir);
  const start_tests_ok = sh([...spec.test, ...tests], work, CHECK_MS, spec.env).ok ? 1 : 0;
  const targets = targetsOf(work, s.r5start, s.first, s.laid);
  const recs = targets.length ? await records(work, s.first, targets, `${t.task}-${arm}-start`) : [];
  if (targets.length) await prRule(t, condition, work, s.first, targets, recs);
  const score_start = mean(recs.map((r) => r.score));

  const row = { task: t.task, arm, seq, status: "", attempts: 0, seconds: "", cost_usd: "", input_tokens: "", output_tokens: "", turns: "",
    target_files: targets.length, start_tests_ok, changed_files: "", added_lines: "", deleted_lines: "", turn_added: 0, turn_deleted: 0,
    tests_ok: "", typecheck_ok: "", tests_edited: 0, score_start: score_start ?? "", score_after: "", denied_calls: "", ended_blocked: "" };

  let prompt = null;
  if (!targets.length) row.status = "no_target";
  else if (arm === "S") prompt = `${S_FIRST_LINE}\n\n${targets.join("\n")}\n\n${r6Footer(tests, !!spec.typecheck)}`;
  else {
    const { fixPrompt } = await appModules();
    const fix = recs.length ? fixPrompt(recs, "lowest") : null;
    if (!fix) row.status = "no_prompt";
    else prompt = `${fix}\n\n${r6Footer(tests, !!spec.typecheck)}`;
  }

  let a = null;
  if (prompt) {
    writeFileSync(join(out, "prompt.txt"), prompt);
    for (;;) {
      row.attempts++;
      if (row.attempts > 1) s = startState(t, condition, install, work, firstDir); // a fresh start state for a re-run
      a = agent(prompt, work, spec);
      writeFileSync(join(out, `stream-${row.attempts}.jsonl`), a.stream);
      if (a.stderr) writeFileSync(join(out, `stderr-${row.attempts}.txt`), a.stderr);
      if (!harnessError(a) || row.attempts > MAX_RERUNS) break;
      log(t.task, arm, `harness error (exit ${a.exitCode}), re-run ${row.attempts}`);
    }
    row.status = a.timedOut ? "timeout" : harnessError(a) ? "error" : "ok";
    // Laid-over test files: was one changed? Then restore them (never through a link the agent left).
    const laidData = laidOverlay(t.repo, t.commit, s.laid);
    for (const [path, data] of Object.entries(laidData)) {
      const now = existsSync(join(work, path)) ? readFileSync(join(work, path)) : null;
      if ((data == null) !== (now == null) || (data && !data.equals(now))) row.tests_edited = 1;
      safeWrite(work, path, data);
    }
  }

  git(work, "add", "-A");
  const laidPaths = s.laid.map((f) => f.path);
  const whole = codeChanges(git(work, "diff", "--cached", "--name-status", "--no-renames", s.r5start), laidPaths);
  const wholePaths = whole.map((c) => c.path);
  if (prompt) writeFileSync(join(out, "diff.patch"), wholePaths.length ? git(work, "diff", "--cached", "--no-renames", s.r5start, "--", ...wholePaths) : "");
  else copyFileSync(join(firstDir, "diff.patch"), join(out, "diff.patch"));
  const turn = codeChanges(git(work, "diff", "--cached", "--name-status", "--no-renames", s.first), laidPaths);
  const turnPaths = turn.map((c) => c.path);
  writeFileSync(join(out, "turn.patch"), turnPaths.length ? git(work, "diff", "--cached", "--no-renames", s.first, "--", ...turnPaths) : "");
  const wc = wholePaths.length ? numstat(git(work, "diff", "--cached", "--numstat", "--no-renames", s.r5start, "--", ...wholePaths)) : {};
  const tc = turnPaths.length ? numstat(git(work, "diff", "--cached", "--numstat", "--no-renames", s.first, "--", ...turnPaths)) : {};
  const sum = (c, k) => Object.values(c).reduce((x, v) => x + v[k], 0);
  Object.assign(row, { changed_files: whole.length, added_lines: sum(wc, "added"), deleted_lines: sum(wc, "deleted"), turn_added: sum(tc, "added"), turn_deleted: sum(tc, "deleted") });
  row.tests_ok = sh([...spec.test, ...tests], work, CHECK_MS, spec.env).ok ? 1 : 0;
  if (spec.typecheck) row.typecheck_ok = spec.typecheck.every((cmd) => sh(cmd, work, TYPECHECK_MS, spec.env).ok) ? 1 : 0;

  // Score of the targets after the turn, from the index; a target the turn deleted is left out.
  const indexed = new Set(git(work, "ls-files").split("\n"));
  const after = [];
  for (const path of targets.filter((p) => indexed.has(p))) {
    const r = await score(path, git(work, "show", `:${path}`), `${t.task}-${arm}-after`);
    if (r.status === "scored") after.push(r.score);
  }
  row.score_after = mean(after) ?? "";
  if (a) {
    let cost = {};
    try { cost = runCost(a.stream); } catch { cost = {}; }
    Object.assign(row, denials(a.stream));
    Object.assign(row, { seconds: a.seconds, cost_usd: cost.costUsd ?? "", input_tokens: cost.inputTokens ?? "", output_tokens: cost.outputTokens ?? "", turns: cost.turns ?? "" });
  }
  return row;
}

// ---- install: one repository's install at a time ----

function keepOnlyInstallOf(repo) {
  const root = join(DATA, "installs");
  if (!existsSync(root)) return;
  for (const d of readdirSync(root)) if (d !== slug(repo)) rmSync(join(root, d), { recursive: true, force: true });
}

function writeCsvs() {
  writeFileSync(join(HERE, "r6-runs.csv"), toCsv(readJsonl(join(DATA, "r6-runs.jsonl")), R6_RUN_COLUMNS));
  writeFileSync(join(HERE, "r6-pr-rule.csv"), toCsv(readJsonl(join(DATA, "r6-pr-rule.jsonl")).sort((a, b) => `${a.task}${a.condition}`.localeCompare(`${b.task}${b.condition}`)), PR_RULE_COLUMNS));
}

function versionOf(cmd, args) {
  try { return execFileSync(cmd, args, { encoding: "utf8" }).trim().split("\n")[0]; } catch { return null; }
}

/** r6-setup.json, written once, before the first second turn. */
function setup() {
  const path = join(HERE, "r6-setup.json");
  if (existsSync(path)) return;
  const info = {
    date: new Date().toISOString(), engine: "http://127.0.0.1:8787 (local wrangler dev, research score, noCache)", engine_cap_usd: ENGINE_CAP,
    mergegrade_app: git(APP, "rev-parse", "HEAD").trim(), mergegrade_analyzer: git(ANALYZER, "rev-parse", "HEAD").trim(),
    model: MODEL, agent_timeout_minutes: AGENT_MS / 60000, max_reruns: MAX_RERUNS,
    node: process.version, claude_code: versionOf("claude", ["--version"]), bun: versionOf("bun", ["--version"]), pnpm: versionOf("pnpm", ["--version"]), npm: versionOf("npm", ["--version"]),
  };
  writeFileSync(path, JSON.stringify(info, null, 2) + "\n");
}

async function run() {
  setup();
  const tasks = new Map(readCsv("r5-tasks.csv").map((t) => [t.task, t]));
  const runsPath = join(DATA, "r6-runs.jsonl");
  const done = new Set(readJsonl(runsPath).map((r) => `${r.task}:${r.arm}`));
  for (const s of readCsv("r6-schedule.csv")) {
    if (done.has(`${s.task}:${s.arm}`)) continue;
    const t = tasks.get(s.task);
    keepOnlyInstallOf(t.repo);
    diskGuard();
    log(`run ${s.seq} ${s.task} ${s.arm} start`);
    const row = await runOne(t, s.arm, Number(s.seq), join(DATA, "r6-runs", `${s.task}-${s.arm}`), join(DATA, "runs", `${s.task}-${condOf(s.arm)}`));
    appendFileSync(runsPath, JSON.stringify(row) + "\n");
    writeCsvs();
    log(`run ${s.seq} ${s.task} ${s.arm} ${row.status} start_tests=${row.start_tests_ok} tests=${row.tests_ok} edited=${row.tests_edited} turn +${row.turn_added}/-${row.turn_deleted} ${row.seconds}s $${row.cost_usd} score ${row.score_start}→${row.score_after}`);
  }
}

async function smoke() {
  setup();
  const c = readCsv("r5-task-candidates.csv").find((x) => x.candidate === "10-06");
  const { tests } = taskFiles(py("files", cloneOf(c.repo), c.commit));
  const t = { task: "smoke", repo: c.repo, commit: c.commit, base: c.base, test_paths: tests.join(" ") };
  const path = join(DATA, "r6-smoke.jsonl");
  const done = new Set(readJsonl(path).map((r) => r.arm));
  for (const arm of ["F", "S"]) {
    if (done.has(arm)) continue;
    keepOnlyInstallOf(t.repo);
    diskGuard();
    const row = await runOne(t, arm, 0, join(DATA, "r6-smoke", arm), join(DATA, "smoke", condOf(arm)));
    appendFileSync(path, JSON.stringify(row) + "\n");
    log("smoke", arm, JSON.stringify(row));
  }
}

// S1 (s1-run.mjs) builds on these; the commands below run only when this file is the script.
export { commitAll, keepOnlyInstallOf, versionOf, APP, ANALYZER, analyzerFiles, appModules };

const step = process.argv[2];
if (import.meta.url !== `file://${process.argv[1]}`) { /* imported */ }
else if (step === "run") await run();
else if (step === "smoke") await smoke();
else if (step === "csv") writeCsvs();
else {
  console.error("usage: node r6-run.mjs smoke | run | csv");
  process.exit(2);
}
