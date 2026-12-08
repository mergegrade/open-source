// X1's measurements and analysis, pure: what a coding agent's run cost (from Claude Code's
// stream-json output), the order trials run in, the checks a pair must pass, and the pilot
// summary. The scripts 1-3 do the I/O. Rules are fixed in PREREGISTRATION.md.
import { StudyError } from "./errors.mjs";

export const BASE_COMMIT = "422449e";
export const PILOT_SEED = 20261208;
export const REPS = 3;
export const PAIRS = [
  { id: "A", path: "src/feedback/prompt.ts", tasks: ["A1", "A2", "A3"] },
  { id: "B", path: "src/setup/files.ts", tasks: ["B1", "B2", "B3"] },
  { id: "C", path: "src/metrics/weekly-markdown.ts", tasks: ["C1", "C2", "C3"] },
];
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
  const trials = pairs.flatMap((p) => p.tasks.flatMap((task) => ["clean", "messy"].flatMap((side) => Array.from({ length: reps }, (_, rep) => ({ pair: p.id, path: p.path, task, side, rep: rep + 1 })))));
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

/** Lines added plus deleted from `git diff --numstat` output, leaving out the hidden test. */
export function editedLines(numstat) {
  return numstat
    .split("\n")
    .filter((l) => l.trim() && !l.endsWith("test/x1-hidden.test.ts"))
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
