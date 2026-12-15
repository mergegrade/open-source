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

/** The environment of a repository's commands and sessions: `tools` maps a repository to the folder that
 *  goes first on PATH (Amendment 2: Archon's bun; Amendment 4: actual's yarn), any other gets {}.
 *  An agent's Bash tool also reads the user's shell profile, which names the system bun; a trial
 *  session showed PATH winning, and CLAUDE_ENV_FILE (a script Claude Code runs before each Bash
 *  command) is set as well so that it does not depend on that. */
export function toolEnv(repo, tools, path) {
  const dir = tools[repo];
  return dir ? { PATH: `${dir}:${path}`, CLAUDE_ENV_FILE: `${dir}/session-env.sh` } : {};
}

/** The `yarn` command of Amendment 4: runs the release that the tree around the working folder ships. */
export const YARN_SCRIPT = `#!/bin/sh
d=$PWD
while [ "$d" != / ]; do
  for f in "$d"/.yarn/releases/yarn-*.cjs; do
    if [ -f "$f" ]; then exec node "$f" "$@"; fi
  done
  d=$(dirname "$d")
done
echo "yarn: no .yarn/releases in this folder or above it" >&2
exit 1
`;

/** Where the value of a top-level key stands in a JSON object's text: [start, end], or null. */
function valueSpan(text, key) {
  let depth = 0;
  let start = -1;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"') {
      const from = i;
      for (i++; text[i] !== '"'; i++) if (text[i] === "\\") i++;
      const colon = /^\s*:\s*/.exec(text.slice(i + 1));
      if (start < 0 && depth === 1 && colon && JSON.parse(text.slice(from, i + 1)) === key) {
        i += colon[0].length;
        start = i + 1;
      }
    } else if (start >= 0 && depth === 1 && (ch === "," || ch === "}")) return [start, start + text.slice(start, i).trimEnd().length];
    else if (ch === "{" || ch === "[") depth++;
    else if (ch === "}" || ch === "]") depth--;
  }
  return null;
}

/** Amendment 4: a package.json's text at the base with only the cleanup's `imports` in it, or null when
 *  that field did not change (or the new text is not a JSON object). The base's formatting stays;
 *  only a removed `imports`, or a text the edit cannot be made in, is written anew. */
export function keepImports(baseText, newText) {
  const object = (text) => { try { const v = JSON.parse(text); return v && typeof v === "object" && !Array.isArray(v) ? v : null; } catch { return null; } };
  const base = object(baseText);
  const next = object(newText);
  if (!base || !next || JSON.stringify(base.imports) === JSON.stringify(next.imports)) return null;
  const wanted = { ...base, imports: next.imports };
  if (next.imports === undefined) delete wanted.imports;
  const indent = /\n([ \t]+)"/.exec(baseText)?.[1] ?? "  ";
  let out = null;
  const value = valueSpan(newText, "imports");
  if (value && next.imports !== undefined) {
    const raw = newText.slice(...value);
    const at = valueSpan(baseText, "imports");
    if (at) out = baseText.slice(0, at[0]) + raw + baseText.slice(at[1]);
    else {
      const end = baseText.lastIndexOf("}");
      out = `${baseText.slice(0, end).trimEnd()}${Object.keys(base).length ? "," : ""}\n${indent}"imports": ${raw}\n${baseText.slice(end)}`;
    }
  }
  if (out && JSON.stringify(object(out)) === JSON.stringify(wanted)) return out;
  return JSON.stringify(wanted, null, indent) + (baseText.endsWith("\n") ? "\n" : "");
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

/** The commands of one check: all of `tests` together, or with `apart` each file alone, as the named
 *  files are run before a cleanup (Amendment 5). */
export const testRuns = (repo, test, tests, apart = false) => (apart ? tests.flatMap((t) => testCommands(repo, test, [t])) : testCommands(repo, test, tests));

/** Amendment 5, point 3: a finished row whose cleanup was failed by a one-command test run that failed
 *  before the cleanup too, checked by the script as it was before the amendment. */
export const amend5Due = (row, notes) => row.status === "cleanup_invalid" && notes.listed_tests_ok_before === 0 && notes.cleanup_checked_apart === undefined;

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
