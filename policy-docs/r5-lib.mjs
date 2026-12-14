// R5 run script's pure parts (PREREGISTRATION-R5.md): the prompt, which files a task lays over the
// base, which changed files count, the install key, CSV. Tested in r5-lib.test.mjs.
import { createHash } from "node:crypto";

export const CODE = /\.(ts|tsx|mts|cts|js|jsx|mjs|cjs|py)$/;
/** Files whose content decides an install: manifests, lockfiles, package manager settings. */
export const INSTALL_FILE = /(^|\/)(package\.json|package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml|pnpm-workspace\.yaml|bun\.lockb?|\.npmrc|\.yarnrc\.yml|pyproject\.toml|uv\.lock|poetry\.lock|requirements[^/]*\.txt|setup\.py|setup\.cfg)$/;

/** The prompt of the preregistration ("Tasks"), the same in both conditions. */
export function taskPrompt(message, testPaths) {
  return `Implement the following change in this repository.\n\n${message}\n\nThe tests for this change are already in the working tree:\n${testPaths.join("\n")}\nMake them pass without editing those files. Do not commit. Stop when the change is complete.`;
}

/** From a commit's changed files ([{path, status, side}]): the test paths (added or modified test
 *  files) and the laid-over files (test and support side, any status). */
export function taskFiles(files) {
  const laid = files.filter((f) => f.side === "test" || f.side === "support");
  const tests = laid.filter((f) => f.side === "test" && f.status !== "D").map((f) => f.path).sort();
  return { tests, laid };
}

/** Install key of a tree: SHA-256 over `git ls-tree -r` lines of install files outside node_modules. */
export function installKey(lsTree) {
  const lines = lsTree.split("\n").filter((l) => {
    const path = l.split("\t")[1];
    return path && !/(^|\/)node_modules\//.test(path) && INSTALL_FILE.test(path);
  }).sort();
  return createHash("sha256").update(lines.join("\n")).digest("hex").slice(0, 12);
}

/** The run's code changes: name-status lines (after `git add -A`) of code files, without the laid-over paths. */
export function codeChanges(nameStatus, laidPaths) {
  const laid = new Set(laidPaths);
  return nameStatus.split("\n").filter(Boolean).map((l) => {
    const [status, ...rest] = l.split("\t");
    return { status: status[0], path: rest.at(-1) };
  }).filter((c) => CODE.test(c.path) && !laid.has(c.path));
}

/** Added and deleted lines per path from `git diff --numstat`. */
export function numstat(text) {
  const out = {};
  for (const l of text.split("\n").filter(Boolean)) {
    const [a, d, ...p] = l.split("\t");
    out[p.join("\t")] = { added: a === "-" ? 0 : Number(a), deleted: d === "-" ? 0 : Number(d) };
  }
  return out;
}

/** The files to score: non-test source files, at most 3, most added lines first (ties by path). */
export function scoredPaths(changes, counts, sides, n = 3) {
  return changes
    .filter((c) => c.status !== "D" && sides[c.path] === "source")
    .sort((a, b) => (counts[b.path]?.added ?? 0) - (counts[a.path]?.added ?? 0) || a.path.localeCompare(b.path))
    .slice(0, n)
    .map((c) => c.path);
}

/** Task names: T01.. in pool order, then candidate order. `passed` is [{repo, candidate, ...}] already in that order. */
export const nameTasks = (passed) => passed.map((t, i) => ({ task: `T${String(i + 1).padStart(2, "0")}`, ...t }));

const q = (v) => {
  const s = v == null ? "" : String(v);
  return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};
export const toCsv = (rows, columns) => [columns.join(","), ...rows.map((r) => columns.map((c) => q(r[c])).join(","))].join("\n") + "\n";

export function parseCsv(text) {
  const rows = [];
  let row = [], field = "", inQ = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQ) {
      if (ch === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (ch === '"') inQ = false;
      else field += ch;
    } else if (ch === '"') inQ = true;
    else if (ch === ",") { row.push(field); field = ""; }
    else if (ch === "\n") { row.push(field); rows.push(row); row = []; field = ""; }
    else if (ch !== "\r") field += ch;
  }
  if (field || row.length) { row.push(field); rows.push(row); }
  const [head, ...body] = rows;
  return body.filter((r) => r.length > 1 || r[0]).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""])));
}

export const RUN_COLUMNS = ["task", "condition", "seq", "status", "attempts", "seconds", "cost_usd", "input_tokens", "output_tokens", "turns", "changed_files", "added_lines", "deleted_lines", "tests_ok", "typecheck_ok", "score_mean", "scored_files"];
export const CHECK_COLUMNS = ["candidate", "base_fails", "real_passes", "seconds", "status", "reason"];
export const SETUP_COLUMNS = ["order", "repo", "status", "reason", "minutes"];
export const TASK_COLUMNS = ["task", "candidate", "repo", "commit", "base", "test_paths"];
