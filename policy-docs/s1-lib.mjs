// S1 run script's pure parts (PREREGISTRATION-S1.md, "Arms" and "What a run leaves"). Tested in
// s1-lib.test.mjs.
import { CODE } from "./r5-lib.mjs";

export const CHECK_COLUMNS = ["candidate", "status", "reason", "seconds"];
export const CLEANUP_COLUMNS = ["cleanup_files", "cleanup_cost_usd", "cleanup_seconds", "cleanup_turns", "cleanup_added", "cleanup_deleted", "cleanup_guard_ok", "cleanup_typecheck_ok",
  "cleanup_tests_edited", "cleanup_score_start", "cleanup_score_after", "cleanup_denied_calls", "cleanup_ended_blocked"];
export const RUN_COLUMNS = ["seq", "task", "arm", "status", ...CLEANUP_COLUMNS, "attempts", "seconds", "cost_usd", "input_tokens", "output_tokens", "turns", "start_tests_fail", "changed_files",
  "added_lines", "deleted_lines", "tests_ok", "typecheck_ok", "tests_edited", "failed_test_runs", "denied_calls", "ended_blocked", "target_score_start", "target_score_after"];

export const words = (cell) => (cell ?? "").split(" ").filter(Boolean);

/** The neighbours E cleans: the 3 with the lowest score, ties by path. `scores` is
 *  [{ path, status, score }]; a file the engine did not score is passed over. */
export function lowestScored(scores, n = 3) {
  return scores.filter((s) => s.status === "scored" && typeof s.score === "number")
    .sort((a, b) => a.score - b.score || (a.path < b.path ? -1 : 1)).slice(0, n).map((s) => s.path);
}

/** The tests a cleanup is told to keep: the guard tests, then the base tests named after the
 *  cleaned neighbours ({path: [tests]}), each once. */
export const listedTests = (guards, named = {}) => [...new Set([...guards, ...Object.values(named).flat()])];

/** A cleanup turn's changed paths ([{ status, path }]) split (Amendment 1): `kept`, code files outside
 *  the test, support and heavy-test sides and outside `.claude/`; `tests`, the test-side files put
 *  back, of which `edited` existed before the turn; `other`, everything else put back (documents,
 *  agent instruction files and settings, data files). */
export function splitCleanup(changes, sides) {
  const isTest = (c) => ["test", "support", "heavy"].includes(sides[c.path]);
  const isCode = (c) => CODE.test(c.path) && !/(^|\/)\.claude\//i.test(c.path);
  const tests = changes.filter(isTest);
  return { kept: changes.filter((c) => !isTest(c) && isCode(c)), tests, edited: tests.filter((c) => c.status !== "A"), other: changes.filter((c) => !isTest(c) && !isCode(c)) };
}

/** `git diff --name-status -z --no-renames` as [{ status, path }]. */
export function nameStatusZ(text) {
  const parts = text.split("\0").filter(Boolean);
  const out = [];
  for (let i = 0; i + 1 < parts.length; i += 2) out.push({ status: parts[i][0], path: parts[i + 1] });
  return out;
}

/** The repository's set-up with the yarn release a tree really ships: R5's entry names one
 *  `.yarn/releases/yarn-<version>.cjs`, and an older tree ships another version of it. */
export function withYarnRelease(spec, releases) {
  const own = releases.find((p) => /^\.yarn\/releases\/yarn-[^/]+\.cjs$/.test(p));
  if (!own) return spec;
  return JSON.parse(JSON.stringify(spec).replaceAll(/\.yarn\/releases\/yarn-[\w.-]+?\.cjs/g, own));
}

/** Amendment 2: Archon's commands and sessions find the separate bun first. Other repositories: {}.
 *  An agent's Bash tool also reads the user's shell profile, which names the system bun; a trial
 *  session showed PATH winning, and CLAUDE_ENV_FILE (a script Claude Code runs before each Bash
 *  command) is set as well so that it does not depend on that. */
export function toolEnv(repo, bunDir, envFile, path) {
  return repo === "coleam00/Archon" ? { PATH: `${bunDir}:${path}`, CLAUDE_ENV_FILE: envFile } : {};
}

/** Packages whose tests a run from the root never includes (Amendment 3). */
const OWN_ROOT = { "actualbudget/actual": ["packages/desktop-client"] };

/** The commands that run `tests`, as [{ cmd, dir }], dir relative to the tree: one from the root, and
 *  one from the package's folder, with package-relative paths, per package of OWN_ROOT. */
export function testCommands(repo, test, tests) {
  const out = [];
  let rest = tests;
  for (const dir of OWN_ROOT[repo] ?? []) {
    const own = rest.filter((p) => p.startsWith(`${dir}/`));
    rest = rest.filter((p) => !own.includes(p));
    if (own.length) out.push({ cmd: [...test, ...own.map((p) => p.slice(dir.length + 1))], dir });
  }
  return rest.length || !out.length ? [{ cmd: [...test, ...rest], dir: "" }, ...out] : out;
}

/** The bun releases whose test runner printed its banner in a stream ("bun test v1.4.5 (…)"). */
export const bunsSeen = (stream) => [...new Set([...stream.matchAll(/bun test v(\d+\.\d+\.\d+)/g)].map((m) => m[1]))].sort();

const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Whether a Bash command names one of the test paths or starts the test command (at the start of
 *  the line or after a shell separator). */
export function runsTests(command, testPaths, testCommand) {
  if (testPaths.some((p) => command.includes(p))) return true;
  return new RegExp(`(^|[;&|(\\n])\\s*${testCommand.map(escape).join("\\s+")}(?=$|[\\s;&|)])`).test(command);
}

/** failed_test_runs: such Bash calls whose result is an error, up to the first one that is not. */
export function failedTestRuns(stream, testPaths, testCommand) {
  const events = stream.split("\n").filter((l) => l.startsWith("{")).map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean);
  const content = (type) => events.filter((e) => e.type === type && Array.isArray(e.message?.content)).flatMap((e) => e.message.content);
  const failed = new Map(content("user").filter((c) => c?.type === "tool_result").map((c) => [c.tool_use_id, c.is_error === true]));
  let n = 0;
  for (const c of content("assistant")) {
    if (c?.type !== "tool_use" || c.name !== "Bash" || !failed.has(c.id) || !runsTests(c.input?.command ?? "", testPaths, testCommand)) continue;
    if (!failed.get(c.id)) break;
    n++;
  }
  return n;
}
