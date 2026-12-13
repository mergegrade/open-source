// V2 step 1 (V2-PREREGISTRATION.md): eligible file changes of refactor and control commits in one
// repository clone. No scoring here.
//   node v2-mine.mjs <clone dir> <owner/name>   → CSV rows on stdout (header with --header)
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";

// V2c sets MINE_SINCE and MINE_UNTIL (V2C-PREREGISTRATION.md); the defaults are V2's.
export const SINCE = process.env.MINE_SINCE ?? "2025-01-01";
export const UNTIL = process.env.MINE_UNTIL ?? "2026-11-29";
const MAX_COMMIT_FILES = 10;
const PER_COMMIT = 3;

// MergeGrade's scored paths (mergegrade-app src/scoring/language.ts).
const SCORED = /\.(ts|tsx|js|jsx|mjs|cjs|py)$/;
const EXCLUDED =
  /(^|\/)(__tests__|tests?|e2e|dist|build|out|coverage|node_modules|vendor|migrations?|venv|site-packages|__pycache__)\/|(^|\/)\.[^/]+\/|\.(test|spec|stories)\.[^/]+$|\.d\.ts$|\.min\.js$|(^|\/)(test_[^/]*|[^/]*_test|conftest)\.py$/;
const TEST = /(^|\/)(tests?|__tests__)\/|\.(test|spec)\.[^/]+$|(^|\/)(test_[^/]*|[^/]*_test)\.py$/;
const REFACTOR = /\b(refactor|refactors|refactored|refactoring|clean ?up|cleanups?|simplif(y|ies|ied|ication)|tidy)\b/i;
const NOT_REFACTOR = /\b(fix|fixes|fixed|bug|feat|feature|add|adds|added)\b/i;
const CONTROL = /^(feat|fix)(\(|:|!)|\b(fix|fixes|fixed|add|adds|added|support)\b/i;

export const isScored = (p) => SCORED.test(p) && !EXCLUDED.test(p);
export const isTestPath = (p) => TEST.test(p);

/** refactor, control or null for a commit subject and its changed paths. */
export function groupOf(subject, paths) {
  if (REFACTOR.test(subject)) return !NOT_REFACTOR.test(subject) && !paths.some(isTestPath) ? "refactor" : null;
  return CONTROL.test(subject) ? "control" : null;
}

/** Commits of `git log --format=@%H %P%x1f%s --numstat --no-renames`. */
export function parseLog(text) {
  const commits = [];
  for (const block of text.split("\n@").map((b) => b.replace(/^@/, ""))) {
    const [head, ...rest] = block.split("\n");
    if (!head.trim()) continue;
    const [ids, subject = ""] = head.split("\x1f");
    const [sha, parent] = ids.trim().split(" ");
    const files = rest.filter((l) => l.includes("\t")).map((l) => {
      const [a, d, path] = l.split("\t");
      return { path, added: a === "-" ? NaN : Number(a), deleted: d === "-" ? NaN : Number(d) };
    });
    commits.push({ sha, parent, subject, files });
  }
  return commits;
}

/** Why a file change fails rules 2–3, or "" when it passes. */
export function sizeProblem(before, after, change) {
  if (before < 40 || before > 600) return "size";
  if (Math.abs(after - before) > 0.2 * before) return "size change";
  if (change.added + change.deleted < 0.1 * before) return "churn";
  return "";
}

const lineCount = (text) => (text === "" ? 0 : text.replace(/\n$/, "").split("\n").length);

function show(dir, rev) {
  const r = spawnSync("git", ["-C", dir, "show", rev], { encoding: "utf8", maxBuffer: 1 << 26 });
  return r.status === 0 ? r.stdout : null;
}

export function mine(dir, repo) {
  const log = spawnSync("git", ["-C", dir, "log", "--first-parent", `--since=${SINCE}`, `--until=${UNTIL}`, "--no-renames", "--format=@%H %P%x1f%s", "--numstat"], { encoding: "utf8", maxBuffer: 1 << 30 });
  const rows = [];
  for (const c of parseLog(log.stdout)) {
    if (!c.parent || c.files.length > MAX_COMMIT_FILES) continue;
    const group = groupOf(c.subject, c.files.map((f) => f.path));
    if (!group) continue;
    const kept = [];
    for (const f of c.files) {
      if (!isScored(f.path) || !Number.isFinite(f.added)) continue;
      const before = show(dir, `${c.parent}:${f.path}`);
      const after = show(dir, `${c.sha}:${f.path}`);
      if (before === null || after === null) continue;
      const lb = lineCount(before);
      const la = lineCount(after);
      if (sizeProblem(lb, la, f)) continue;
      kept.push({ repo, sha: c.sha, parent: c.parent, path: f.path, group, linesBefore: lb, linesAfter: la, added: f.added, deleted: f.deleted, commitFiles: c.files.length, subject: c.subject.replace(/[\r\n]/g, " ") });
    }
    rows.push(...kept.sort((a, b) => b.added + b.deleted - (a.added + a.deleted)).slice(0, PER_COMMIT));
  }
  return rows;
}

const KEYS = ["repo", "sha", "parent", "path", "group", "linesBefore", "linesAfter", "added", "deleted", "commitFiles", "subject"];
const quote = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replaceAll('"', '""')}"` : String(v));

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [dir, repo, flag] = process.argv.slice(2);
  if (flag === "--header") console.log(KEYS.join(","));
  for (const r of mine(dir, repo)) console.log(KEYS.map((k) => quote(r[k])).join(","));
}
