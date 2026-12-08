// X1's I/O helpers for the scripts: a history-free snapshot of a repository at its base commit
// (so an agent cannot read the other version from git history), running Claude Code headless in
// it, and running the checks. Everything here touches the disk or a process. A "repo" is an
// entry of x1.REPOS or a pair (which carries its repository's fields): { dir, base, env, ... }.
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { StudyError } from "./errors.mjs";
import { BASE_COMMIT } from "./x1.mjs";

const run = (cmd, args, cwd, input) => execFileSync(cmd, args, { cwd, encoding: "utf8", input, maxBuffer: 1 << 30, stdio: ["pipe", "pipe", "pipe"] });

/** The pilot passed a clone path for mergegrade-app at BASE_COMMIT; the main runs pass a repo. */
const asRepo = (repo) => (typeof repo === "string" ? { dir: repo, base: BASE_COMMIT, env: {} } : repo);

/** node_modules directories of a clone, outermost only, up to three levels down (the root and
 *  workspace packages), as paths relative to the clone. */
export function nodeModulesDirs(dir, rel = "", depth = 0) {
  const out = [];
  for (const e of readdirSync(join(dir, rel), { withFileTypes: true })) {
    if (!e.isDirectory() || e.name === ".git") continue;
    const path = rel ? `${rel}/${e.name}` : e.name;
    if (e.name === "node_modules") out.push(path);
    else if (depth < 2) out.push(...nodeModulesDirs(dir, path, depth + 1));
  }
  return out;
}

/** A fresh directory with the repository's tree at its base commit, `overrides` (path -> text)
 *  written over it, the clone's node_modules linked in, and one commit named "base". */
export function snapshot(repo, dest, overrides = {}) {
  const { dir, base } = asRepo(repo);
  rmSync(dest, { recursive: true, force: true });
  mkdirSync(dest, { recursive: true });
  execFileSync("tar", ["-x", "-C", dest], { input: archiveBuffer(dir, base), maxBuffer: 1 << 30 });
  for (const [path, text] of Object.entries(overrides)) writeFileSync(join(dest, path), text);
  for (const nm of nodeModulesDirs(dir)) if (existsSync(join(dest, nm, ".."))) symlinkSync(join(dir, nm), join(dest, nm));
  const env = { ...process.env, GIT_AUTHOR_NAME: "x1", GIT_AUTHOR_EMAIL: "x1@example.invalid", GIT_COMMITTER_NAME: "x1", GIT_COMMITTER_EMAIL: "x1@example.invalid" };
  for (const args of [["init", "-q"], ["add", "-A"], ["commit", "-q", "--no-verify", "-m", "base"]]) execFileSync("git", args, { cwd: dest, env, maxBuffer: 1 << 30 });
  return dest;
}

/** git archive writes binary tar; read it as a Buffer instead of text. */
export function archiveBuffer(dir, base = BASE_COMMIT) {
  return execFileSync("git", ["-C", dir, "archive", "--format=tar", base], { maxBuffer: 1 << 30 });
}

/** The pilot's Bash allowance (mergegrade-app); other repositories pass their own in `bash`. */
export const PILOT_BASH = ["Bash(npx vitest:*)", "Bash(npm test:*)", "Bash(npm run typecheck:*)", "Bash(npx tsc:*)"];

/** Claude Code's flags: edits allowed, Bash limited to the repository's test and type-check
 *  commands, project settings only, no MCP servers, no saved sessions. */
export const claudeFlags = (bash = PILOT_BASH) => [
  "--output-format", "stream-json", "--verbose",
  "--permission-mode", "acceptEdits",
  "--allowedTools", "Read", "Edit", "Write", "Glob", "Grep", ...bash,
  "--setting-sources", "project",
  "--strict-mcp-config",
  "--no-session-persistence",
];

export const CLAUDE_FLAGS = claudeFlags();

/** One headless Claude Code run in `cwd`; returns its stream-json text and whether it ended in
 *  time. The model is fixed by X1_MODEL (default claude-sonnet-5-5). */
export function claude(prompt, cwd, { timeoutMs = 15 * 60_000, bash = PILOT_BASH, env = {} } = {}) {
  const model = process.env.X1_MODEL ?? "claude-sonnet-5-5";
  const r = spawnSync("claude", ["-p", prompt, "--model", model, ...claudeFlags(bash)], { cwd, encoding: "utf8", timeout: timeoutMs, maxBuffer: 1 << 30, env: { ...process.env, ...env } });
  return { stream: r.stdout ?? "", ok: r.status === 0 && !r.error, stderr: r.stderr ?? "" };
}

/** Whether a command succeeds in `cwd` (tests, type check). */
export function passes(cmd, args, cwd, timeoutMs = 10 * 60_000, env = {}) {
  const r = spawnSync(cmd, args, { cwd, encoding: "utf8", timeout: timeoutMs, maxBuffer: 1 << 30, env: { ...process.env, ...env } });
  return r.status === 0;
}

/** Whether every command of a list ([cmd, ...args]) succeeds, in order, in `cwd`. */
export const passesAll = (cmds, cwd, env = {}) => cmds.every(([cmd, ...args]) => passes(cmd, args, cwd, undefined, env));

/** A repository's test suite and type check both pass in `cwd`. */
export const suiteAndTypes = (repo, cwd) => passesAll([...repo.test, ...repo.typecheck], cwd, repo.env);

export const git = (cwd, ...args) => run("git", args, cwd);

/** The internal scorer (POST /internal/score-file): the production engine's score of one file. */
export async function scoreFile(path, source) {
  const token = process.env.INTERNAL_TOKEN;
  if (!token) throw new StudyError("MergeGrade", "set INTERNAL_TOKEN");
  const origin = process.env.X1_ORIGIN ?? "https://app.mergegrade.dev";
  const res = await fetch(`${origin}/internal/score-file`, { method: "POST", headers: { authorization: `Bearer ${token}`, "content-type": "application/json" }, body: JSON.stringify({ path, source }) });
  if (res.status !== 200) throw new StudyError("MergeGrade", `${res.status} scoring ${path}`);
  const out = await res.json();
  if (out.result?.status !== "scored") throw new StudyError("MergeGrade", `${path} was not scored`);
  return out.result.score;
}

export const ensureDir = (dir) => (existsSync(dir) ? dir : (mkdirSync(dir, { recursive: true }), dir));
