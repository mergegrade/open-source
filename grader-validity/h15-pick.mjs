// H15/H16 files (H15-PREREGISTRATION.md, "Files"; Amendment 1). One step at a time, each resumable:
//   node h15-pick.mjs baseline     snapshot each X1 repository at its base commit and run its suite and
//                                  type check there; a repository that fails is dropped
//   node h15-pick.mjs candidates   product path rule, TS/TSX/JS/JSX/MJS, not tests, 80-600 non-blank lines,
//                                  at least one function (analyzer 7b5ffd1); at most 90 per repository, seed 20261215
//   INTERNAL_TOKEN=… node h15-pick.mjs score    each candidate once on the local engine (81171d0, noCache)
//   node h15-pick.mjs select       bands (or terciles), 20 per band round robin; writes h15-candidates.csv
//                                  (repo, path, lines, score) and h15-files.csv
// Working data (scores with criteria, analyzer findings) stays in H15_DATA, outside the repository.
// Run under run-env.sh's x1env so the X1 clone paths and a clean PATH apply.
import { existsSync, readFileSync, statSync, writeFileSync, appendFileSync } from "node:fs";
import { join } from "node:path";
import { execFileSync } from "node:child_process";
import { REPOS } from "../agent-pairs/x1.mjs";
import { snapshot, passesAll } from "../agent-pairs/harness.mjs";
import { assignBands, CANDIDATE_EXT, candidateBySize, FILE_COLUMNS, nonBlankLines, sampleCandidates, selectFiles, SEED, toCsv } from "./h15-lib.mjs";
import { analyzerFiles, appModules, checkCheckouts, DATA, ensureDir, scoreLocal, spent, APP_COMMIT } from "./h15-io.mjs";

const REPO_ORDER = Object.keys(REPOS);
const baseDir = (repo) => join(DATA, "base", repo);
const readJson = (p) => JSON.parse(readFileSync(p, "utf8"));
const writeJson = (p, v) => writeFileSync(p, JSON.stringify(v, null, 1) + "\n");
const log = (...a) => console.error(...a);

async function baseline() {
  ensureDir(join(DATA, "base"));
  const out = existsSync(join(DATA, "baseline.json")) ? readJson(join(DATA, "baseline.json")) : {};
  for (const key of REPO_ORDER) {
    if (out[key]) continue;
    const repo = REPOS[key];
    const dir = snapshot(repo, baseDir(key));
    const t0 = Date.now();
    const tests_ok = passesAll(repo.test, dir, repo.env);
    const t1 = Date.now();
    const types_ok = passesAll(repo.typecheck, dir, repo.env);
    out[key] = { base: repo.base, tests_ok, types_ok, testSeconds: Math.round((t1 - t0) / 1000), typeSeconds: Math.round((Date.now() - t1) / 1000) };
    writeJson(join(DATA, "baseline.json"), out);
    log(key, JSON.stringify(out[key]));
  }
}

const kept = () => {
  const b = readJson(join(DATA, "baseline.json"));
  return REPO_ORDER.filter((k) => b[k]?.tests_ok && b[k]?.types_ok);
};

async function candidates() {
  checkCheckouts();
  const { isScoredPath } = await appModules();
  const eligible = {};
  const analyzer = {};
  for (const key of kept()) {
    const dir = baseDir(key);
    const files = execFileSync("git", ["-C", dir, "ls-files"], { encoding: "utf8", maxBuffer: 1 << 28 }).split("\n").filter(Boolean);
    // Path rule first, so symlinked node_modules and other non-sources are never read.
    const bySize = files.filter((p) => CANDIDATE_EXT.test(p) && isScoredPath(p) && statSync(join(dir, p)).isFile() && candidateBySize(p, readFileSync(join(dir, p), "utf8"), isScoredPath));
    const per = await analyzerFiles(dir, bySize);
    eligible[key] = bySize.filter((p) => (per[p]?.functions ?? 0) > 0);
    for (const p of eligible[key]) analyzer[`${key}:${p}`] = { functions: per[p].functions, issues: per[p].issues ?? [] };
    log(key, `files ${files.length}, path and size ${bySize.length}, with a function ${eligible[key].length}`);
  }
  const sample = sampleCandidates(eligible, SEED);
  const rows = Object.entries(sample).flatMap(([repo, paths]) =>
    paths.map((path, i) => ({ repo, path, order: i + 1, lines: nonBlankLines(readFileSync(join(baseDir(repo), path), "utf8")), functions: analyzer[`${repo}:${path}`].functions })));
  writeJson(join(DATA, "candidates.json"), rows);
  writeJson(join(DATA, "analyzer.json"), Object.fromEntries(rows.map((r) => [`${r.repo}:${r.path}`, analyzer[`${r.repo}:${r.path}`]])));
  log(`candidates ${rows.length}`, Object.fromEntries(Object.entries(sample).map(([k, v]) => [k, v.length])));
}

const scoresPath = () => join(DATA, "scores.jsonl");
const readScores = () => (existsSync(scoresPath()) ? readFileSync(scoresPath(), "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : []);

async function score() {
  checkCheckouts();
  const { RUBRIC_VERSION } = await appModules();
  const done = new Set(readScores().map((s) => `${s.repo}:${s.path}`));
  const rows = readJson(join(DATA, "candidates.json"));
  let n = 0;
  for (const c of rows) {
    if (done.has(`${c.repo}:${c.path}`)) continue;
    const r = await scoreLocal(c.path, readFileSync(join(baseDir(c.repo), c.path), "utf8"), "candidate");
    appendFileSync(scoresPath(), JSON.stringify({ repo: c.repo, path: c.path, status: r.status, score: r.score ?? null, criteria: r.criteria ?? null, castLines: r.castLines ?? [], engineLines: r.lines, inputTokens: r.inputTokens, app: APP_COMMIT, rubric: RUBRIC_VERSION, at: new Date().toISOString() }) + "\n");
    if (++n % 20 === 0) log(`scored ${n}, spend US$${spent().toFixed(3)}`);
  }
  log(`done; spend US$${spent().toFixed(3)}`);
}

async function select() {
  const cands = readJson(join(DATA, "candidates.json"));
  const scores = new Map(readScores().map((s) => [`${s.repo}:${s.path}`, s]));
  const scored = cands.map((c) => ({ ...c, s: scores.get(`${c.repo}:${c.path}`) })).filter((c) => c.s?.status === "scored").map((c) => ({ ...c, score: c.s.score }));
  const unscored = cands.length - scored.length;
  const bands = assignBands(scored);
  const picked = selectFiles(bands.rows, kept());
  const analyzer = readJson(join(DATA, "analyzer.json"));
  writeJson(join(DATA, "files.json"), picked.map(({ s, ...f }) => ({ ...f, criteria: s.criteria, castLines: s.castLines, engineLines: s.engineLines, issues: analyzer[`${f.repo}:${f.path}`].issues })));
  writeJson(join(DATA, "selection.json"), { rule: bands.rule, cuts: bands.cuts, fixedCounts: bands.counts, unscored, scored: scored.length });
  writeFileSync("h15-candidates.csv", toCsv(scored.map((c) => ({ repo: c.repo, path: c.path, lines: c.lines, score: c.score })), ["repo", "path", "lines", "score"]));
  writeFileSync("h15-files.csv", toCsv(picked, FILE_COLUMNS));
  log(JSON.stringify({ rule: bands.rule, cuts: bands.cuts, fixedCounts: bands.counts, unscored, scored: scored.length, picked: picked.length }));
}

const steps = { baseline, candidates, score, select };
const step = steps[process.argv[2]];
if (!step) {
  console.error("usage: node h15-pick.mjs baseline|candidates|score|select");
  process.exit(2);
}
ensureDir(DATA);
await step();
