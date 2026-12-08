// X2's data and analysis, pure: does a better MergeGrade score make later changes to a file
// narrower? The unit is a change event, one commit x one graded file it touched in the 180 days
// after grading. The rules below are fixed in X2-PREREGISTRATION.md; change them only by amendment.
import { StudyError } from "./errors.mjs";
import { invert, normalPValue, solve } from "./stats.mjs";
import { AS_OF, FIX_MESSAGE, fileKey } from "./study.mjs";

const DAY_MS = 86_400_000;
export const WINDOW_DAYS = 180;
export const WINDOW_END = new Date(Date.parse(AS_OF) + WINDOW_DAYS * DAY_MS).toISOString();
export const AUTHOR_LOOKBACK_START = new Date(Date.parse(AS_OF) - 365 * DAY_MS).toISOString();
export const MAX_FILES = 100;
export const SMALL_FILES = 30;
const FOLDS = 5;

const SOURCE_EXTENSION = /\.(js|jsx|ts|tsx|mjs|cjs|mts|cts|py|vue|svelte)$/;
const TEST_PATH = /(^|\/)(tests?|__tests__|spec|e2e|fixtures?)\/|\.(test|spec)\.[^/]+$|(^|\/)test_[^/]*\.py$|_test\.py$/;
const NOT_AUTHORED = /\.d\.ts$|\.min\.js$|(^|\/)(dist|build|vendor|node_modules|generated)\//;
const BOT = /\[bot\]|dependabot|renovate/i;

/** Whether a path counts toward change breadth: hand-written, non-test source. */
export const isSource = (path) => SOURCE_EXTENSION.test(path) && !TEST_PATH.test(path) && !NOT_AUTHORED.test(path);

export const isBot = (name, email) => BOT.test(name) || BOT.test(email);

const HEADER = "@@";

/** The `--format` that parseLog reads: a marker line per commit, tab-separated fields. */
export const LOG_FORMAT = `${HEADER}%H%x09%cI%x09%ae%x09%an%x09%s`;

function parseHeader(line) {
  const [sha, date, email, name, ...subject] = line.slice(HEADER.length).split("\t");
  return { sha, date, email, name, subject: subject.join("\t"), files: [] };
}

function parseNumstat(line) {
  const [added, deleted, ...rest] = line.split("\t");
  const binary = added === "-" || deleted === "-";
  return { path: rest.join("\t"), churn: binary ? null : Number(added) + Number(deleted) };
}

/** Commits from `git log --numstat --format=LOG_FORMAT` output, each with its changed files. */
export function parseLog(text) {
  const commits = [];
  for (const line of text.split("\n")) {
    if (line.startsWith(HEADER)) commits.push(parseHeader(line));
    else if (line.trim() && commits.length) commits.at(-1).files.push(parseNumstat(line));
  }
  return commits;
}

/** Commits per author email: the experience measure for the year before grading. */
export function authorCounts(emails) {
  const counts = new Map();
  for (const email of emails) counts.set(email, (counts.get(email) ?? 0) + 1);
  return counts;
}

function keepCommit(c) {
  return Date.parse(c.date) <= Date.parse(WINDOW_END) && !isBot(c.name, c.email) && c.files.length <= MAX_FILES;
}

/** x2-changes.csv rows for one repository: a row per commit x graded path it touched. */
export function changeRows(repo, commits, gradedPaths, authors) {
  return commits.filter(keepCommit).flatMap((c) => {
    const sources = c.files.filter((f) => isSource(f.path)).map((f) => f.path);
    return c.files
      .filter((f) => gradedPaths.has(f.path) && f.churn !== null)
      .map((f) => ({
        repo,
        path: f.path,
        sha: c.sha,
        date: c.date,
        fix: FIX_MESSAGE.test(c.subject) ? 1 : 0,
        authorPrior: authors.get(c.email) ?? 0,
        files: c.files.length,
        breadth: sources.filter((p) => p !== f.path).length,
        churn: f.churn,
      }));
  });
}

const languageOf = (path) => (/\.py$/.test(path) ? "py" : "js");

function fileTable(scores, prior, lookback, criteria) {
  const priorBy = new Map(prior.map((r) => [fileKey(r), Number(r.priorCommits)]));
  const fullBy = new Map(lookback.map((r) => [fileKey(r), Number(r.fullLookback) === 1]));
  const criteriaBy = new Map(criteria.map((r) => [fileKey(r), r]));
  return new Map(scores.map((s) => [fileKey(s), { s, prior: priorBy.get(fileKey(s)), full: fullBy.get(fileKey(s)) ?? true, c: criteriaBy.get(fileKey(s)) }]));
}

const criterion = (row, name) => (row && row[name] !== "" && row[name] !== undefined ? Number(row[name]) : null);

/** Change events joined with their file's score, size, prior activity and criteria, as numbers.
 *  An event whose file has no prior.csv row is an error, not a silent drop. */
export function toEvents(changes, { scores, prior, lookback = [], criteria = [] }) {
  const files = fileTable(scores, prior, lookback, criteria);
  return changes.map((r) => {
    const f = files.get(fileKey(r));
    if (!f) throw new StudyError(r.repo, `${r.path} is not a graded file`);
    if (f.prior === undefined) throw new StudyError(r.repo, `${r.path} is missing from prior.csv`);
    const logLines = Math.log(Math.max(1, Number(f.s.lines)));
    return {
      repo: r.repo, file: fileKey(r), language: languageOf(r.path),
      score: Number(f.s.score), logLines, logLines2: logLines ** 2, lines: Number(f.s.lines),
      logPrior: Math.log1p(f.prior), fix: Number(r.fix), logAuthor: Math.log1p(Number(r.authorPrior)),
      files: Number(r.files), fullLookback: f.full,
      logBreadth: Math.log1p(Number(r.breadth)), logChurn: Math.log1p(Number(r.churn)),
      analysability: criterion(f.c, "analysability"), cohesion: criterion(f.c, "cohesion"), testability: criterion(f.c, "testability"),
    };
  });
}

/** OLS with an intercept and CR1 cluster-robust standard errors. */
export function clusteredOls(X, y, clusters) {
  const D = X.map((x) => [1, ...x]);
  const k = D[0].length;
  const xtx = Array.from({ length: k }, (_, a) => Array.from({ length: k }, (__, b) => D.reduce((s, x) => s + x[a] * x[b], 0)));
  const beta = solve(xtx, Array.from({ length: k }, (_, a) => D.reduce((s, x, i) => s + x[a] * y[i], 0)));
  const bread = invert(xtx);
  const meat = clusterMeat(D, y, beta, clusters);
  const g = new Set(clusters).size;
  const scale = (g / (g - 1)) * ((D.length - 1) / (D.length - k));
  const cov = multiply(multiply(bread, meat), bread);
  return beta.map((coef, j) => ({ coef, se: Math.sqrt(scale * cov[j][j]) }));
}

function clusterMeat(D, y, beta, clusters) {
  const k = beta.length;
  const sums = new Map();
  D.forEach((x, i) => {
    const e = y[i] - x.reduce((s, v, j) => s + v * beta[j], 0);
    const u = sums.get(clusters[i]) ?? new Array(k).fill(0);
    x.forEach((v, j) => (u[j] += v * e));
    sums.set(clusters[i], u);
  });
  const meat = Array.from({ length: k }, () => new Array(k).fill(0));
  for (const u of sums.values()) for (let a = 0; a < k; a++) for (let b = 0; b < k; b++) meat[a][b] += u[a] * u[b];
  return meat;
}

function multiply(A, B) {
  return A.map((row) => B[0].map((_, j) => row.reduce((s, v, t) => s + v * B[t][j], 0)));
}

const BASE = (e) => [e.logLines, e.logLines2, e.logPrior, e.fix, e.logAuthor];

/** Indicator columns for each level of `key` after the first, so the levels act as fixed effects. */
function dummies(events, key) {
  const levels = [...new Set(events.map(key))].sort();
  return (e) => levels.slice(1).map((l) => (key(e) === l ? 1 : 0));
}

/** The effect of `exposure` (per unit) on `outcome`, as a ratio with its 95% CI and p. */
export function effect(events, { outcome = "logBreadth", exposure = (e) => e.score / 10, base = BASE, cells = (e) => e.repo } = {}) {
  const fixed = dummies(events, cells);
  const X = events.map((e) => [exposure(e), ...base(e), ...fixed(e)]);
  const [, b] = clusteredOls(X, events.map((e) => e[outcome]), events.map((e) => e.file));
  return { events: events.length, files: new Set(events.map((e) => e.file)).size, ratio: Math.exp(b.coef), low: Math.exp(b.coef - 1.96 * b.se), high: Math.exp(b.coef + 1.96 * b.se), p: normalPValue(b.coef / b.se) };
}

export const MIN_EVENTS = 500;
export const MIN_FILES = 200;

/** The preregistered verdict for the primary effect. */
export function verdict(r) {
  if (r.events < MIN_EVENTS || r.files < MIN_FILES) return "underpowered";
  if (r.ratio <= 0.95 && r.high < 1) return "narrower changes";
  if (r.low >= 0.95 && r.high <= 1.05) return "no meaningful effect";
  if (r.low > 1) return "wider changes";
  return "inconclusive";
}

/** Fold of a file: a stable hash, so all events of a file share a fold. */
export function foldOf(file) {
  let h = 0;
  for (const ch of file) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return h % FOLDS;
}

function predictOls(trainX, trainY, testX) {
  const D = trainX.map((x) => [1, ...x]);
  const k = D[0].length;
  const xtx = Array.from({ length: k }, (_, a) => Array.from({ length: k }, (__, b) => D.reduce((s, x) => s + x[a] * x[b], 0)));
  const beta = solve(xtx, Array.from({ length: k }, (_, a) => D.reduce((s, x, i) => s + x[a] * trainY[i], 0)));
  return testX.map((x) => beta[0] + x.reduce((s, v, j) => s + v * beta[j + 1], 0));
}

/** Out-of-sample squared error by file folds. Repository indicators are built from each fold's
 *  training events: a small repository can be missing from a training fold, and an indicator
 *  built from all events would then be all zero (or, for the baseline, collinear with the rest).
 *  A test event of a repository absent from training falls back to the baseline. */
function cvError(events, columns) {
  let sum = 0;
  for (let fold = 0; fold < FOLDS; fold++) {
    const train = events.filter((e) => foldOf(e.file) !== fold);
    const test = events.filter((e) => foldOf(e.file) === fold);
    if (!train.length || !test.length) continue;
    const fixed = dummies(train, (e) => e.repo);
    const row = (e) => [...columns(e), ...fixed(e)];
    const predicted = predictOls(train.map(row), train.map((e) => e.logBreadth), test.map(row));
    test.forEach((e, i) => (sum += (e.logBreadth - predicted[i]) ** 2));
  }
  return sum / events.length;
}

/** Out-of-sample MSE without and with the score, and the percent reduction from adding it. */
export function addedValue(events) {
  const without = cvError(events, BASE);
  const withScore = cvError(events, (e) => [e.score / 10, ...BASE(e)]);
  return { without, withScore, reduction: (100 * (without - withScore)) / without };
}

/** Within-repository quintile of file size, for the size-cell sensitivity check. */
export function sizeCells(events) {
  const byRepo = new Map();
  for (const e of events) byRepo.set(e.repo, [...(byRepo.get(e.repo) ?? []), e.lines]);
  const cut = new Map([...byRepo].map(([repo, lines]) => [repo, [...new Set(lines)].sort((a, b) => a - b)]));
  return (e) => {
    const sorted = cut.get(e.repo);
    return `${e.repo}#${Math.min(4, Math.floor((5 * sorted.indexOf(e.lines)) / sorted.length))}`;
  };
}

const SENSITIVITY = [
  ["Full 90-day lookback only", (ev) => ({ events: ev.filter((e) => e.fullLookback) })],
  [`Commits changing ≤ ${SMALL_FILES} files`, (ev) => ({ events: ev.filter((e) => e.files <= SMALL_FILES) })],
  ["Size cells (repository × size quintile) instead of the quadratic", (ev) => ({ events: ev, cells: sizeCells(ev), base: (e) => [e.logPrior, e.fix, e.logAuthor] })],
  ["JavaScript/TypeScript only", (ev) => ({ events: ev.filter((e) => e.language === "js") })],
  ["Python only", (ev) => ({ events: ev.filter((e) => e.language === "py") })],
  ["Secondary: lines changed in the file", (ev) => ({ events: ev, outcome: "logChurn" })],
];

/** Every number results-x2.md reports. */
export function analyze(events) {
  const primary = effect(events);
  const sensitivity = SENSITIVITY.map(([label, pick]) => {
    const { events: subset, ...options } = pick(events);
    return { label, ...safeEffect(subset, options) };
  });
  const exploratory = ["analysability", "cohesion", "testability"].map((name) => {
    const subset = events.filter((e) => e[name] !== null);
    return { label: `${name} (per 1 point, 1–5)`, ...safeEffect(subset, { exposure: (e) => e[name] }) };
  });
  return { primary, verdict: verdict(primary), added: addedValue(events), sensitivity, exploratory };
}

/** A sensitivity or exploratory effect: too small a subset, or one whose design cannot be
 *  fitted (a constant or duplicated column), is reported as such instead of stopping the run.
 *  The primary effect never goes through here. */
function safeEffect(events, options) {
  if (events.length < 20) return { events: events.length, files: 0, ratio: null };
  try {
    return effect(events, options);
  } catch (err) {
    if (!(err instanceof StudyError)) throw err;
    return { events: events.length, files: new Set(events.map((e) => e.file)).size, ratio: null };
  }
}

const fmt = (r) => (r.ratio === null ? "not estimable" : `${r.ratio.toFixed(3)} (${r.low.toFixed(3)}–${r.high.toFixed(3)})`);
const row = (r) => `| ${r.label} | ${r.events} | ${r.files} | ${fmt(r)} | ${r.ratio === null ? "" : r.p.toFixed(3)} |`;

/** results-x2.md from analyze's result. */
export function x2Markdown(a) {
  const p = a.primary;
  return [
    "# X2 stage 1: do better-scored files make later changes narrower? Results",
    "",
    `${p.events} change events on ${p.files} graded files, first-parent commits from grading (≈${AS_OF.slice(0, 10)}) to ${WINDOW_END.slice(0, 10)}. Preregistered in X2-PREREGISTRATION.md.`,
    "",
    "Ratio of (1 + other source files changed in the same commit) per 10 score points, holding log lines (quadratic), prior-90-day commits, fix commit, author experience and the repository; 95% CI clustered by file. **Below 1 means changes to better-scored files touch fewer other files.**",
    "",
    "| Model | Events | Files | Ratio (95% CI) | p |",
    "|---|---:|---:|---|---:|",
    row({ label: "★ Primary: change breadth per 10 points", ...p }),
    ...a.sensitivity.map(row),
    "",
    `**Verdict (preregistered rule): ${a.verdict}.**`,
    "",
    `Added value, 5-fold CV by file: mean squared error ${a.added.without.toFixed(4)} without the score, ${a.added.withScore.toFixed(4)} with it (${a.added.reduction.toFixed(2)}% reduction).`,
    "",
    "## Exploratory (not preregistered for a verdict)",
    "",
    "| Model | Events | Files | Ratio (95% CI) | p |",
    "|---|---:|---:|---|---:|",
    ...a.exploratory.map(row),
    "",
  ].join("\n");
}
