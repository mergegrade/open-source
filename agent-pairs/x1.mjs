// X1's measurements and analysis, pure: what a coding agent's run cost (from Claude Code's
// stream-json output), the order trials run in, the checks a pair must pass, and the pilot
// summary. The scripts 1-3 do the I/O. Rules are fixed in PREREGISTRATION.md.
import { homedir } from "node:os";
import { join } from "node:path";
import { StudyError } from "./errors.mjs";

export const BASE_COMMIT = "422449e";
export const PILOT_SEED = 20261208;
export const REPS = 3;
export const MAIN_SEED = 20261209;
export const MAIN_REPS = 5;

const clone = (name) => process.env[`X1_DIR_${name.replace(/\W/g, "_").toUpperCase()}`] ?? join(homedir(), "projects", name);

/** The repositories pairs come from: where the local clone is (override with X1_DIR_<NAME>),
 *  the base commit, how to run its tests and type check, where the hidden test goes and how it
 *  runs, the finishing line of the prompt, and the Bash commands the agent may run. `env` is
 *  added to every child process in that repository. */
export const REPOS = {
  app: {
    repo: "mergegrade/mergegrade-app", dir: clone("mergegrade-x1-app"), base: BASE_COMMIT,
    test: [["npm", "test", "--silent"]], typecheck: [["npm", "run", "typecheck", "--silent"]],
    hidden: "test/x1-hidden.test.ts", hiddenRun: (h) => ["npx", "vitest", "run", h],
    finish: "`npm test` and `npm run typecheck` must pass.",
    bash: ["Bash(npx vitest:*)", "Bash(npm test:*)", "Bash(npm run typecheck:*)", "Bash(npx tsc:*)"], env: {},
  },
  analyzer: {
    repo: "mergegrade/mergegrade-analyzer", dir: clone("mergegrade-x1-repos/mergegrade-analyzer"), base: "0bfab152b3f34082a5def5497fc2735e0284b523",
    test: [["npm", "test", "--silent"]], typecheck: [["npx", "tsc", "-p", "jsconfig.json"]],
    hidden: "test/x1-hidden.test.mjs", hiddenRun: (h) => ["node", "--test", h],
    finish: "`npm test` and `npx tsc -p jsconfig.json` must pass.",
    bash: ["Bash(node --test:*)", "Bash(npm test:*)", "Bash(npx tsc:*)"], env: {},
  },
  hono: {
    repo: "honojs/hono", dir: clone("mergegrade-x1-repos/honojs__hono"), base: "2cbeadda34892425470464f5fbfabc07439e88ae",
    test: [["npm", "test", "--silent", "--", "--maxWorkers=2"]], typecheck: [["npx", "tsc", "--noEmit", "-p", "tsconfig.build.json"], ["npx", "tsc", "--noEmit", "-p", "tsconfig.spec.json"]],
    hidden: "src/x1-hidden.test.ts", hiddenRun: (h) => ["npx", "vitest", "run", "--maxWorkers=2", "--project", "main", "--coverage.enabled=false", h],
    finish: "`npm test`, `npx tsc --noEmit -p tsconfig.build.json` and `npx tsc --noEmit -p tsconfig.spec.json` must pass.",
    bash: ["Bash(npx vitest:*)", "Bash(npm test:*)", "Bash(npx tsc:*)"], env: {},
  },
  excalidraw: {
    repo: "excalidraw/excalidraw", dir: clone("mergegrade-x1-repos/excalidraw__excalidraw"), base: "c08be69618dcac9386817bced03d2d79883e50b6",
    // The harness's own test runs use at most 2 vitest workers (CPU load on the Mac); the
    // agent's runs are unchanged.
    test: [["npm", "test", "--silent", "--", "--maxWorkers=2", "--minWorkers=1"]], typecheck: [["npx", "tsc"]],
    hidden: "packages/x1-hidden.test.ts", hiddenRun: (h) => ["npx", "vitest", "run", "--maxWorkers=2", "--minWorkers=1", h],
    finish: "`npm test` and `npx tsc` must pass.",
    bash: ["Bash(npx vitest:*)", "Bash(npm test:*)", "Bash(yarn test:*)", "Bash(npx tsc:*)"], env: { CI: "true" },
  },
};

const pair = (repo, p) => ({ ...REPOS[repo], repoKey: repo, direction: "degrade", ...p });

/** The pilot's pairs (mergegrade-app at BASE_COMMIT, all degraded). */
export const PAIRS = [
  pair("app", { id: "A", path: "src/feedback/prompt.ts", tasks: ["A1", "A2", "A3"] }),
  pair("app", { id: "B", path: "src/setup/files.ts", tasks: ["B1", "B2", "B3"] }),
  pair("app", { id: "C", path: "src/metrics/weekly-markdown.ts", tasks: ["C1", "C2", "C3"] }),
];

const tasksOf = (id) => [1, 2, 3, 4].map((n) => `${id}${n}`);

/** The main experiment's 12 pairs (Amendment 1): 6 degrade a well-scored file, 6 refactor a
 *  file scoring < 70. At most 4 per repository, at least 4 repositories. */
export const MAIN_PAIRS = [
  pair("app", { id: "D", path: "src/metrics/point-rates.ts" }),
  pair("app", { id: "E", path: "src/feedback/render.ts" }),
  pair("analyzer", { id: "F", path: "src/osv.mjs" }),
  pair("analyzer", { id: "G", path: "src/analyze.mjs" }),
  pair("hono", { id: "H", path: "src/middleware/cors/index.ts" }),
  pair("excalidraw", { id: "I", path: "packages/math/src/point.ts" }),
  pair("hono", { id: "J", path: "src/middleware/method-override/index.ts", direction: "refactor" }),
  pair("hono", { id: "K", path: "src/utils/accept.ts", direction: "refactor" }),
  pair("hono", { id: "L", path: "src/utils/html.ts", direction: "refactor" }),
  pair("excalidraw", { id: "M", path: "packages/excalidraw/clients.ts", direction: "refactor" }),
  pair("excalidraw", { id: "N", path: "packages/excalidraw/components/Stats/utils.ts", direction: "refactor" }),
  pair("excalidraw", { id: "O", path: "packages/element/src/image.ts", direction: "refactor" }),
].map((p) => ({ ...p, tasks: tasksOf(p.id) }));

/** The side Claude Code wrote: the messy side of a degrade pair, the clean side of a refactor
 *  pair. The other side is the file as it is at the base commit. */
export const generatedSide = (p) => (p.direction === "refactor" ? "clean" : "messy");

/** The file name a pair's generated side is stored under in pairs/<id>/ (messy.ts in the pilot). */
export const variantFile = (p) => `${generatedSide(p)}${p.path.slice(p.path.lastIndexOf("."))}`;

export const MIN_GAP = 10;
export const SIZE_TOLERANCE = 0.1;

const COMMENT = /^\s*(\/\/|\/\*|\*)/;

/** Lines and comment lines of a source text, counted as the pair rule counts them. */
export function shape(text) {
  const lines = text.replace(/\n$/, "").split("\n");
  return { lines: lines.length, comments: lines.filter((l) => COMMENT.test(l)).length };
}

/** Exported names, so a messy version keeps the clean version's public surface. */
export function exportedNames(text) {
  const names = [...text.matchAll(/^export\s+(?:declare\s+)?(?:async\s+)?(?:const|let|function|class|interface|type|enum)\s+([A-Za-z0-9_$]+)/gm)].map((m) => m[1]);
  return [...new Set(names)].sort();
}

const within = (a, b) => Math.abs(a - b) <= SIZE_TOLERANCE * Math.max(a, 1);

/** Why a candidate messy version fails the pair rule, or [] when it passes. Scores may be null
 *  before grading; the gap is then not checked. */
export function pairProblems(clean, messy, scores = null) {
  const c = shape(clean);
  const m = shape(messy);
  const problems = [];
  if (!within(c.lines, m.lines)) problems.push(`lines ${c.lines} vs ${m.lines} (more than ±10%)`);
  if (!within(c.comments, m.comments)) problems.push(`comment lines ${c.comments} vs ${m.comments} (more than ±10%)`);
  if (exportedNames(clean).join() !== exportedNames(messy).join()) problems.push("exported names differ");
  if (scores && !(scores.clean - scores.messy >= MIN_GAP)) problems.push(`score gap ${(scores.clean - scores.messy).toFixed(1)} < ${MIN_GAP}`);
  return problems;
}

/** A seeded pseudo-random generator (mulberry32), so the trial order can be re-created. */
export function random(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Every trial (pair x task x side x rep) in a seeded random order. */
export function schedule(pairs = PAIRS, reps = REPS, seed = PILOT_SEED) {
  const trials = pairs.flatMap((p) => p.tasks.flatMap((task) => ["clean", "messy"].flatMap((side) => Array.from({ length: reps }, (_, rep) => ({ pair: p.id, repo: p.repoKey, path: p.path, task, side, rep: rep + 1 })))));
  const next = random(seed);
  for (let i = trials.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [trials[i], trials[j]] = [trials[j], trials[i]];
  }
  return trials.map((t, i) => ({ ...t, order: i + 1, id: `${t.task}-${t.side}-${t.rep}` }));
}

const READ_TOOLS = new Set(["Read"]);
const EDIT_TOOLS = new Set(["Edit", "Write", "MultiEdit", "NotebookEdit"]);

function toolUses(events) {
  return events
    .filter((e) => e.type === "assistant")
    .flatMap((e) => e.message?.content ?? [])
    .filter((c) => c.type === "tool_use");
}

/** What one Claude Code run cost, from its stream-json lines: tokens, turns, files read and read
 *  again, edit calls, time and the CLI's cost figure. A run with no result line is an error. */
export function runCost(jsonl) {
  const events = jsonl.split("\n").filter((l) => l.trim()).map((l) => JSON.parse(l));
  const result = events.findLast((e) => e.type === "result");
  if (!result) throw new StudyError("stream-json", "no result line: the run did not finish");
  const u = result.usage ?? {};
  const uses = toolUses(events);
  const reads = uses.filter((t) => READ_TOOLS.has(t.name)).map((t) => t.input?.file_path ?? "");
  return {
    inputTokens: (u.input_tokens ?? 0) + (u.cache_creation_input_tokens ?? 0) + (u.cache_read_input_tokens ?? 0),
    outputTokens: u.output_tokens ?? 0,
    turns: result.num_turns ?? 0,
    reads: reads.length,
    revisits: reads.length - new Set(reads).size,
    edits: uses.filter((t) => EDIT_TOOLS.has(t.name)).length,
    toolCalls: uses.length,
    durationMs: result.duration_ms ?? 0,
    costUsd: result.total_cost_usd ?? 0,
    error: result.is_error ? 1 : 0,
  };
}

/** Lines added plus deleted from `git diff --numstat` output, leaving out the hidden test
 *  (test/x1-hidden.test.ts, src/x1-hidden.test.ts, test/x1-hidden.test.mjs, ...). */
export function editedLines(numstat) {
  return numstat
    .split("\n")
    .filter((l) => l.trim() && !/x1-hidden\.test\.m?[jt]s$/.test(l))
    .reduce((s, l) => {
      const [a, d] = l.split("\t");
      return s + (a === "-" ? 0 : Number(a) + Number(d));
    }, 0);
}

const mean = (xs) => xs.reduce((s, x) => s + x, 0) / xs.length;
const sd = (xs) => (xs.length < 2 ? 0 : Math.sqrt(xs.reduce((s, x) => s + (x - mean(xs)) ** 2, 0) / (xs.length - 1)));

/** Messy-over-clean ratio of a measure's geometric mean for one task (log-scale difference). */
function taskRatio(rows, key) {
  const log = (side) => rows.filter((r) => r.side === side).map((r) => Math.log1p(Number(r[key])));
  const c = log("clean");
  const m = log("messy");
  if (!c.length || !m.length) return null;
  return { diff: mean(m) - mean(c), within: Math.sqrt((sd(c) ** 2 + sd(m) ** 2) / 2) };
}

export const MEASURES = ["inputTokens", "outputTokens", "turns", "reads", "revisits", "edits", "editedLines", "durationMs"];

/** Pilot summary per measure: geometric-mean ratio messy/clean across tasks with a t-interval
 *  over tasks, and the within-cell SD of the log measure (for sizing the main experiment). */
export function pilotSummary(rows, tCritical = 2.306) {
  const ok = rows.filter((r) => Number(r.harnessError) === 0);
  const tasks = [...new Set(ok.map((r) => r.task))].sort();
  return MEASURES.map((key) => {
    const per = tasks.map((t) => taskRatio(ok.filter((r) => r.task === t), key)).filter(Boolean);
    const diffs = per.map((p) => p.diff);
    const m = mean(diffs);
    const half = (tCritical * sd(diffs)) / Math.sqrt(diffs.length);
    return { key, tasks: diffs.length, ratio: Math.exp(m), low: Math.exp(m - half), high: Math.exp(m + half), withinSd: mean(per.map((p) => p.within)) };
  });
}

/** Pass rate per task and side, and the run counts the pilot gates read. */
export function passTable(rows) {
  const tasks = [...new Set(rows.map((r) => r.task))].sort();
  return tasks.map((task) => {
    const rate = (side) => {
      const r = rows.filter((x) => x.task === task && x.side === side && Number(x.harnessError) === 0);
      return { passed: r.filter((x) => Number(x.passed) === 1).length, runs: r.length };
    };
    return { task, clean: rate("clean"), messy: rate("messy") };
  });
}

/** The preregistered pilot gates: go to the main experiment only when all hold. */
export function pilotGates(rows) {
  const errors = rows.filter((r) => Number(r.harnessError) === 1).length;
  const dead = passTable(rows).filter((t) => t.clean.passed + t.messy.passed === 0).map((t) => t.task);
  return { harnessErrorShare: errors / rows.length, deadTasks: dead, go: errors / rows.length < 0.1 && dead.length === 0 };
}

const f3 = (x) => x.toFixed(3);

/** results-pilot.md. */
export function pilotMarkdown(rows) {
  const gates = pilotGates(rows);
  return [
    "# X1 pilot: results",
    "",
    `${rows.length} runs (${rows.filter((r) => Number(r.harnessError) === 0).length} without harness error). Descriptive only: the pilot sets up the main experiment and gives no verdict.`,
    "",
    "Ratio messy / clean of each measure's geometric mean, averaged over tasks (95% t-interval over tasks). **Above 1 means the agent spent more on the messy version.**",
    "",
    "| Measure | Tasks | Ratio (95% CI) | Within-cell SD (log) |",
    "|---|---:|---|---:|",
    ...pilotSummary(rows).map((s) => `| ${s.key} | ${s.tasks} | ${f3(s.ratio)} (${f3(s.low)}–${f3(s.high)}) | ${f3(s.withinSd)} |`),
    "",
    "| Task | Clean passed | Messy passed |",
    "|---|---:|---:|",
    ...passTable(rows).map((t) => `| ${t.task} | ${t.clean.passed}/${t.clean.runs} | ${t.messy.passed}/${t.messy.runs} |`),
    "",
    `Gates: harness errors ${(100 * gates.harnessErrorShare).toFixed(1)}% (needs < 10%), tasks no run passed: ${gates.deadTasks.join(", ") || "none"}. **${gates.go ? "Go" : "No go"} for the main experiment.**`,
    "",
  ].join("\n");
}

// ---------- task rules (Amendment 1) ----------

const KEYWORDS = new Set(["if", "for", "while", "switch", "catch", "return", "function", "else", "do", "try", "new", "typeof", "await", "with", "constructor"]);
const DECLARATIONS = [
  /^\s*(?:export\s+)?(?:default\s+)?(?:return\s+)?(?:async\s+)?function\s*\*?\s*([A-Za-z0-9_$]+)/,
  // A function-valued const: an arrow with its parameters on this line, a parameter list
  // continued on the next lines, a generic arrow, a function expression, or an IIFE.
  /^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z0-9_$]+)\s*(?::[^=]+)?=\s*(?:async\s+)?(?:\(*\((?:[^()]|\([^()]*\))*\)\s*(?::[^=]+)?=>|\(\s*[{[]?\s*$|[A-Za-z0-9_$]+\s*=>|function\b|<)/,
  // A class or object method: its body opens on this line, or its parameters continue below.
  /^\s+(?:(?:public|private|protected|static|async|get|set|readonly)\s+)*#?([A-Za-z0-9_$]+)\s*(?:<[^>]*>)?\s*\((?:[^;]*\)\s*(?::[^{;]*)?\{|\s*)$/,
];

/** The function declared on a line (function, arrow or function-valued const, class method),
 *  or null. */
export function declaredFunction(line) {
  for (const re of DECLARATIONS) {
    const m = line.match(re);
    if (m && !KEYWORDS.has(m[1])) return m[1];
  }
  return null;
}

/** Names of the functions a source text declares. */
export const functionNames = (text) => [...new Set(text.split("\n").map(declaredFunction).filter(Boolean))].sort();

const stripCode = (line) => line.replace(/\/\/.*$/, "").replace(/(["'`])(?:\\.|(?!\1).)*\1/g, '""');

/** Line ranges (1-based, inclusive) of every declared function, by brace matching; a function
 *  without a braced body ends at the line closing its expression (a ";" or the next line that is
 *  not indented deeper). */
export function functionRanges(lines) {
  const indent = (l) => l.match(/^\s*/)[0].length;
  const out = [];
  lines.forEach((line, i) => {
    const name = declaredFunction(line);
    if (!name) return;
    let depth = 0;
    let parens = 0;
    let opened = false;
    let end = lines.length - 1;
    for (let j = i; j < lines.length; j++) {
      // Braces inside the parameter list (destructuring, object types) do not open the body.
      for (const ch of stripCode(lines[j])) {
        if (ch === "(") parens++;
        else if (ch === ")") parens--;
        else if (ch === "{" && (parens <= 0 || opened)) (depth++, (opened = true));
        else if (ch === "}" && (parens <= 0 || opened)) depth--;
      }
      if (opened && depth <= 0) { end = j; break; }
      const next = lines[j + 1];
      const continues = next !== undefined && /^\s*(?:[)\]}>:]|=>)/.test(next);
      if (!opened && parens <= 0 && (/;\s*$/.test(lines[j]) || (j > i && next !== undefined && next.trim() && indent(next) <= indent(line) && !continues))) { end = j; break; }
    }
    out.push({ name, start: i + 1, end: end + 1 });
  });
  return out;
}

/** The innermost function whose range holds a 1-based line, or null. */
export function enclosingFunction(lines, lineNo, ranges = functionRanges(lines)) {
  const holding = ranges.filter((r) => r.start <= lineNo && lineNo <= r.end);
  return holding.length ? holding.reduce((a, b) => (b.start > a.start ? b : a)).name : null;
}

/** Changed line numbers on both sides of a unified diff with -U0 hunks, for one file. */
export function changedLines(diff) {
  const old = [];
  const now = [];
  for (const m of diff.matchAll(/^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/gm)) {
    const [a, b, c, d] = [m[1], m[2] ?? "1", m[3], m[4] ?? "1"].map(Number);
    for (let i = 0; i < b; i++) old.push(a + i);
    for (let i = 0; i < d; i++) now.push(c + i);
  }
  return { old, now };
}

/** What a reference change does to the pair file: lines changed (added + deleted) and the
 *  functions it touches, from the file before and after and the -U0 diff between them. */
export function referenceShape(before, after, diff) {
  const { old, now } = changedLines(diff);
  const b = before.split("\n");
  const a = after.split("\n");
  const rb = functionRanges(b);
  const ra = functionRanges(a);
  const fns = new Set([...old.map((n) => enclosingFunction(b, n, rb)), ...now.map((n) => enclosingFunction(a, n, ra))].filter(Boolean));
  return { lines: old.length + now.length, functions: [...fns].sort() };
}

export const MIN_REFERENCE_LINES = 15;
export const MIN_REFERENCE_FUNCTIONS = 2;

/** Why a task's reference change on one side is too small, or []. */
export function referenceProblems(shape) {
  const out = [];
  if (shape.lines < MIN_REFERENCE_LINES) out.push(`reference changes ${shape.lines} lines (< ${MIN_REFERENCE_LINES})`);
  if (shape.functions.length < MIN_REFERENCE_FUNCTIONS) out.push(`reference touches ${shape.functions.length} function(s) (< ${MIN_REFERENCE_FUNCTIONS})`);
  return out;
}

/** Function names a task text mentions, from a list (word-bounded, case-sensitive). The task
 *  should name behaviour, not the functions to change. */
export const namedFunctions = (taskText, names) => names.filter((n) => n.length > 2 && new RegExp(`(^|[^A-Za-z0-9_$])${n.replace(/\$/g, "\\$")}([^A-Za-z0-9_$]|$)`).test(taskText));

/** Calibration (Amendment 1): a task is replaced if its one clean-side run used fewer turns. */
export const MIN_CALIBRATION_TURNS = 3;
