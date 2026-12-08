// X1's I/O helpers for scripts 1 and 2: a history-free snapshot of mergegrade-app at the base
// commit (so an agent cannot read the clean version from git history), running Claude Code
// headless in it, and running the checks. Everything here touches the disk or a process.
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { StudyError } from "./errors.mjs";
import { BASE_COMMIT } from "./x1.mjs";

const run = (cmd, args, cwd, input) => execFileSync(cmd, args, { cwd, encoding: "utf8", input, maxBuffer: 1 << 30, stdio: ["pipe", "pipe", "pipe"] });

/** A fresh directory with mergegrade-app's tree at BASE_COMMIT, `overrides` (path -> text)
 *  written over it, the app's node_modules linked in, and one commit named "base". */
export function snapshot(appDir, dest, overrides = {}) {
  rmSync(dest, { recursive: true, force: true });
  mkdirSync(dest, { recursive: true });
  execFileSync("tar", ["-x", "-C", dest], { input: archiveBuffer(appDir) });
  for (const [path, text] of Object.entries(overrides)) writeFileSync(join(dest, path), text);
  symlinkSync(join(appDir, "node_modules"), join(dest, "node_modules"));
  const env = { ...process.env, GIT_AUTHOR_NAME: "x1", GIT_AUTHOR_EMAIL: "x1@example.invalid", GIT_COMMITTER_NAME: "x1", GIT_COMMITTER_EMAIL: "x1@example.invalid" };
  for (const args of [["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "base"]]) execFileSync("git", args, { cwd: dest, env });
  return dest;
}

/** git archive writes binary tar; read it as a Buffer instead of text. */
export function archiveBuffer(appDir) {
  return execFileSync("git", ["-C", appDir, "archive", "--format=tar", BASE_COMMIT], { maxBuffer: 1 << 30 });
}

export const CLAUDE_FLAGS = [
  "--output-format", "stream-json", "--verbose",
  "--permission-mode", "acceptEdits",
  "--allowedTools", "Read", "Edit", "Write", "Glob", "Grep", "Bash(npx vitest:*)", "Bash(npm test:*)", "Bash(npm run typecheck:*)", "Bash(npx tsc:*)",
  "--setting-sources", "project",
  "--strict-mcp-config",
  "--no-session-persistence",
];

/** One headless Claude Code run in `cwd`; returns its stream-json text and whether it ended in
 *  time. The model is fixed by X1_MODEL (default claude-sonnet-5-5). */
export function claude(prompt, cwd, timeoutMs = 15 * 60_000) {
  const model = process.env.X1_MODEL ?? "claude-sonnet-5-5";
  const r = spawnSync("claude", ["-p", prompt, "--model", model, ...CLAUDE_FLAGS], { cwd, encoding: "utf8", timeout: timeoutMs, maxBuffer: 1 << 30 });
  return { stream: r.stdout ?? "", ok: r.status === 0 && !r.error, stderr: r.stderr ?? "" };
}

/** Whether a command succeeds in `cwd` (tests, type check). */
export function passes(cmd, args, cwd, timeoutMs = 10 * 60_000) {
  const r = spawnSync(cmd, args, { cwd, encoding: "utf8", timeout: timeoutMs, maxBuffer: 1 << 30 });
  return r.status === 0;
}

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
