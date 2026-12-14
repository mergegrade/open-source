// H15/H16 runs (H15-PREREGISTRATION.md, "Runs" and "Measures per run"; Amendment 1). 60 files x 2
// prompts in the seeded order, each in a fresh history-free snapshot (X1 harness): Claude Code
// headless, claude-sonnet-5-5, X1's flags and the repository's Bash allowance, 15 minutes. A harness
// error (not an agent failure) is re-run at most twice; a timeout is a run that is not valid.
// Resumable: a run already in runs.jsonl is skipped. Before and after copies of the target and the
// files a run created, the prompt, the stream and the diff are kept in H15_DATA/runs/<id>/, outside
// the repository. h15-runs.csv is rewritten from runs.jsonl after every run.
//   INTERNAL_TOKEN=… node h15-run.mjs                    all 120 runs
//   INTERNAL_TOKEN=… node h15-run.mjs --smoke <repo>:<path>   one G and one P run on a scored candidate
//                                                       that is not among the 60 (not data: smoke.jsonl)
// Run under run-env.sh's x1env.
import { spawnSync } from "node:child_process";
import { appendFileSync, copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { REPOS, runCost } from "../agent-pairs/x1.mjs";
import { claudeFlags, git, passesAll, snapshot } from "../agent-pairs/harness.mjs";
import { addedPaths, diffCounts, exportedNames, harnessError, pointsReached, RUN_COLUMNS, schedule, toCsv } from "./h15-lib.mjs";
import { checkCheckouts, DATA, ensureDir, scoreLocal, spent } from "./h15-io.mjs";
import { promptFor } from "./h15-prompt.mjs";
import { structuralOf } from "./h15-structural.mjs";

const MODEL = "claude-sonnet-5-5";
const TIMEOUT_MS = 15 * 60_000;
const MAX_RERUNS = 2;
const WORK = () => join(DATA, "work", "run");
const readJson = (p) => JSON.parse(readFileSync(p, "utf8"));
const readLines = (p) => (existsSync(p) ? readFileSync(p, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);
const log = (...a) => console.error(new Date().toISOString().slice(11, 19), ...a);

/** One headless agent run; never throws. */
function agent(prompt, dir, repo) {
  const t0 = Date.now();
  const r = spawnSync("claude", ["-p", prompt, "--model", MODEL, ...claudeFlags(repo.bash)], { cwd: dir, encoding: "utf8", timeout: TIMEOUT_MS, maxBuffer: 1 << 30, env: { ...process.env, ...repo.env } });
  const timedOut = r.error?.code === "ETIMEDOUT" || (r.signal === "SIGTERM" && Date.now() - t0 >= TIMEOUT_MS - 1000);
  return { stream: r.stdout ?? "", stderr: r.stderr ?? "", exitCode: r.status, timedOut, seconds: Math.round((Date.now() - t0) / 1000) };
}

const copyInto = (from, to) => {
  mkdirSync(dirname(to), { recursive: true });
  copyFileSync(from, to);
};

/** One run of file `f` (an entry of files.json) with prompt `which`; returns its row and keeps its
 *  files in `out`. */
async function runOne(f, which, id, out) {
  const repo = REPOS[f.repo];
  const { text: prompt, named } = await promptFor(f, which);
  ensureDir(out);
  writeFileSync(join(out, "prompt.txt"), prompt);
  let a;
  let dir;
  let attempts = 0;
  for (;;) {
    attempts++;
    dir = snapshot(repo, WORK());
    a = agent(prompt, dir, repo);
    writeFileSync(join(out, `stream-${attempts}.jsonl`), a.stream);
    if (a.stderr) writeFileSync(join(out, `stderr-${attempts}.txt`), a.stderr);
    if (!harnessError(a) || attempts > MAX_RERUNS) break;
    log(id, `harness error (exit ${a.exitCode}), re-run ${attempts}`);
  }
  const status = a.timedOut ? "timeout" : harnessError(a) ? "error" : "ok";
  git(dir, "add", "-A");
  const numstat = git(dir, "diff", "--cached", "--numstat", "HEAD");
  const created = addedPaths(git(dir, "diff", "--cached", "--name-status", "HEAD"));
  writeFileSync(join(out, "diff.patch"), git(dir, "diff", "--cached", "HEAD"));
  const beforeText = git(dir, "show", `HEAD:${f.path}`);
  const targetNow = join(dir, f.path);
  const afterText = existsSync(targetNow) ? readFileSync(targetNow, "utf8") : null;
  writeFileSync(join(ensureDir(join(out, "before", dirname(f.path))), f.path.split("/").pop()), beforeText);
  if (afterText != null) copyInto(targetNow, join(out, "after", f.path));
  const createdTexts = {};
  for (const p of created) {
    if (!existsSync(join(dir, p))) continue;
    copyInto(join(dir, p), join(out, "after", p));
    createdTexts[p] = readFileSync(join(dir, p), "utf8");
  }
  writeFileSync(join(out, "run.json"), JSON.stringify({ id, file_id: f.file_id, repo: f.repo, path: f.path, prompt: which, created, attempts, status }, null, 1));
  const changed = numstat.trim() ? 1 : 0;

  const tests_ok = passesAll(repo.test, dir, repo.env) ? 1 : 0;
  const types_ok = passesAll(repo.typecheck, dir, repo.env) ? 1 : 0;
  const exports_same = afterText != null && exportedNames(f.path, beforeText).join("\n") === exportedNames(f.path, afterText).join("\n") ? 1 : 0;
  const valid = status === "ok" && tests_ok && types_ok && exports_same ? 1 : 0;

  const s = await structuralOf({ dir, path: f.path, beforeText, afterText, created: createdTexts });
  let after = null;
  if (afterText != null) after = await scoreLocal(f.path, afterText, `run ${id}`);
  const afterScored = after?.status === "scored" ? after : null;
  let cost = {};
  try {
    cost = runCost(a.stream);
  } catch {
    cost = {};
  }
  const row = {
    file_id: f.file_id, repo: f.repo, path: f.path, band: f.band, prompt: which, status, changed, tests_ok, types_ok, exports_same, valid,
    score_before: f.score, score_after: afterScored?.score ?? null,
    structural: s.any ? 1 : 0, s_extract_function: s.extractFunction ? 1 : 0, s_extract_module: s.extractModule ? 1 : 0, s_flatten: s.flatten ? 1 : 0,
    ...diffCounts(numstat, f.path),
    output_tokens: cost.outputTokens ?? null, turns: cost.turns ?? null, seconds: a.seconds,
    analysability_before: f.criteria.analysability, analysability_after: afterScored?.criteria?.analysability ?? null,
    cohesion_before: f.criteria.cohesion, cohesion_after: afterScored?.criteria?.cohesion ?? null,
    points_named: which === "P" ? named.length : null, points_reached: which === "P" ? pointsReached(named, afterScored?.criteria) : null,
  };
  writeFileSync(join(out, "measures.json"), JSON.stringify({ structural: s, after_status: after?.status ?? null, attempts, named }, null, 1));
  return row;
}

async function main() {
  checkCheckouts();
  const files = readJson(join(DATA, "files.json"));
  const smokeAt = process.argv.indexOf("--smoke");
  if (smokeAt > 0) {
    const key = process.argv[smokeAt + 1];
    if (files.some((f) => `${f.repo}:${f.path}` === key)) throw new Error(`${key} is among the 60`);
    const s = readLines(join(DATA, "scores.jsonl")).find((x) => `${x.repo}:${x.path}` === key && x.status === "scored");
    if (!s) throw new Error(`${key} is not a scored candidate`);
    const issues = readJson(join(DATA, "analyzer.json"))[key].issues;
    const f = { ...s, file_id: "smoke", band: "smoke", issues };
    const smokeDone = new Set(readLines(join(DATA, "smoke.jsonl")).map((r) => r.prompt));
    for (const which of ["G", "P"]) {
      if (smokeDone.has(which)) continue;
      const id = `smoke-${which}`;
      const row = await runOne(f, which, id, join(DATA, "smoke", id));
      appendFileSync(join(DATA, "smoke.jsonl"), JSON.stringify(row) + "\n");
      log(id, JSON.stringify(row));
    }
    log(`engine spend US$${spent().toFixed(3)}`);
    return;
  }
  const byId = new Map(files.map((f) => [f.file_id, f]));
  const runsPath = join(DATA, "runs.jsonl");
  const done = new Set(readLines(runsPath).map((r) => `${r.file_id}:${r.prompt}`));
  for (const r of schedule(files)) {
    if (done.has(`${r.file_id}:${r.prompt}`)) continue;
    const id = `${String(r.order).padStart(3, "0")}-${r.file_id}-${r.prompt}`;
    log(`run ${id} start`);
    const row = await runOne(byId.get(r.file_id), r.prompt, id, join(DATA, "runs", id));
    appendFileSync(runsPath, JSON.stringify({ order: r.order, ...row }) + "\n");
    writeFileSync("h15-runs.csv", toCsv(readLines(runsPath), RUN_COLUMNS));
    log(`run ${id} ${row.status} valid=${row.valid} structural=${row.structural} delta=${row.score_after == null ? "-" : (row.score_after - row.score_before).toFixed(1)} ${row.seconds}s; spend US$${spent().toFixed(3)}`);
  }
}

await main();
