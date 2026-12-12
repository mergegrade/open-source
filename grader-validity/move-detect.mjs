// M (M-PREREGISTRATION.md): find code a change moved from one file to another.
//
// A move is a run of at least WINDOW tokens that the change removed from file A and added to a
// different file B. Tokens ignore layout, comment-only lines, import lines and the `export` keyword,
// so a split that re-indents, re-wraps or exports the moved functions still matches. A file renamed
// by git is the same file, so a rename is never a move.
//
//   node move-detect.mjs files <before-file> <path> -- <after-file> <path> [<after-file> <path> ...]
//       the first after-file replaces the before-file at the same path; the others are new files
//   node move-detect.mjs git <repo-dir> <base-sha> <head-sha>
//   → one JSON line: { files, moves: [{ from, to, tokens, toNew, toShare }], flagged, splitOut }
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

export const WINDOW = 30; // tokens in one matching window
export const MIN_MOVED = 60; // tokens moved from A to B before the pair counts as a move
export const SPLIT_SHARE = 0.5; // a new file counts as split out when at least this share of it was moved
export const SOURCE = /\.(ts|tsx|js|jsx|mjs|cjs|py)$/;
// Amendment 1: built or vendored output, and any file with a changed line this long, is not source.
export const GENERATED_PATH = /(^|\/)(dist|build|out|vendor|node_modules)\/|\.(min|bundle)\.(js|mjs|cjs)$/;
export const GENERATED_LINE = 1000;

/** Files the product scores: TypeScript/JavaScript and Python sources, no declaration or minified files. */
export function isSource(path) {
  return SOURCE.test(path) && !/\.d\.ts$/.test(path) && !/\.min\.js$/.test(path);
}

/** Amendment 1: a generated, bundled or vendored file (by path, or by a changed line of GENERATED_LINE characters or more). */
export function isGenerated(f) {
  return GENERATED_PATH.test(f.path) || [...f.removed, ...f.added].some((l) => l.length >= GENERATED_LINE);
}

const COMMENT_LINE = /^\s*(\/\/|\/\*|\*|#)/;
const IMPORT_LINE = /^\s*(import\s|import\{|export\s*(\*|\{[^}]*\})\s*(from\s|;|$)|from\s+[\w.]+\s+import\s|(const|let|var)\s+[\w${},\s]+=\s*require\()/;
const TOKEN = /[A-Za-z_$][\w$]*|\d[\w.]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|\S/g;

/** Tokens of one line, or none for a blank, comment-only or import line. `export` is dropped. */
export function lineTokens(line) {
  if (!line.trim() || COMMENT_LINE.test(line) || IMPORT_LINE.test(line)) return [];
  return (line.match(TOKEN) ?? []).filter((t) => t !== "export");
}

export function tokensOf(lines) {
  return lines.flatMap(lineTokens);
}

/**
 * Parse `git diff -U0` output into per-file removed and added lines.
 * @returns {{path: string, oldPath: string|null, isNew: boolean, removed: string[], added: string[]}[]}
 */
export function parseUnifiedDiff(text) {
  const files = [];
  let cur = null;
  for (const line of text.split("\n")) {
    if (line.startsWith("diff --git ")) {
      const m = line.match(/^diff --git a\/(.+) b\/(.+)$/);
      cur = { path: m ? m[2] : "", oldPath: m ? m[1] : null, isNew: false, removed: [], added: [] };
      files.push(cur);
    } else if (!cur) {
      continue;
    } else if (line.startsWith("new file mode")) {
      cur.isNew = true;
      cur.oldPath = null;
    } else if (line.startsWith("deleted file mode")) {
      cur.deleted = true;
    } else if (line.startsWith("rename from ")) {
      cur.oldPath = line.slice("rename from ".length);
    } else if (line.startsWith("rename to ")) {
      cur.path = line.slice("rename to ".length);
    } else if (line.startsWith("+++ ") || line.startsWith("--- ") || line.startsWith("@@")) {
      continue;
    } else if (line.startsWith("+")) {
      cur.added.push(line.slice(1));
    } else if (line.startsWith("-")) {
      cur.removed.push(line.slice(1));
    }
  }
  return files.filter((f) => isSource(f.path) || (f.oldPath && isSource(f.oldPath)));
}

/** Mark which positions of `tokens` start a window found in `index` (a Map window → Set of files). */
function windows(tokens) {
  const out = [];
  for (let i = 0; i + WINDOW <= tokens.length; i++) out.push(tokens.slice(i, i + WINDOW).join("\u0001"));
  return out;
}

/**
 * Moves between files of one change.
 * @param {{path: string, oldPath?: string|null, isNew?: boolean, removed: string[], added: string[]}[]} files
 */
export function detectMoves(files) {
  // Amendment 1: generated files are left out before matching.
  const streams = files.filter((f) => !isGenerated(f)).map((f) => ({ ...f, rem: tokensOf(f.removed), add: tokensOf(f.added) }));
  // Window → indexes of files whose added code holds it.
  const addedIndex = new Map();
  streams.forEach((f, j) => {
    for (const w of windows(f.add)) {
      if (!addedIndex.has(w)) addedIndex.set(w, new Set());
      addedIndex.get(w).add(j);
    }
  });
  const moves = [];
  streams.forEach((a, i) => {
    // Amendment 1: code A removes and adds back (re-indented, re-wrapped) stayed in A, so it is not moved.
    const ownAdded = new Set(windows(a.add));
    const remWindows = windows(a.rem).map((w) => (ownAdded.has(w) ? null : w));
    const remSet = new Set(remWindows.filter(Boolean));
    const coveredFrom = new Map(); // j → Set of token positions in a.rem
    remWindows.forEach((w, pos) => {
      if (!w) return;
      for (const j of addedIndex.get(w) ?? []) {
        if (j === i) continue;
        if (!coveredFrom.has(j)) coveredFrom.set(j, new Set());
        const set = coveredFrom.get(j);
        for (let k = pos; k < pos + WINDOW; k++) set.add(k);
      }
    });
    for (const [j, set] of coveredFrom) {
      const b = streams[j];
      const coveredTo = new Set();
      windows(b.add).forEach((w, pos) => {
        if (remSet.has(w)) for (let k = pos; k < pos + WINDOW; k++) coveredTo.add(k);
      });
      const toShare = b.add.length ? coveredTo.size / b.add.length : 0;
      moves.push({ from: a.path, to: b.path, tokens: set.size, fromDeleted: Boolean(a.deleted), toNew: Boolean(b.isNew), toShare: Math.round(toShare * 1000) / 1000 });
    }
  });
  const counted = moves.filter((m) => m.tokens >= MIN_MOVED);
  return {
    files: files.length,
    generated: files.length - streams.length,
    moves: counted.sort((x, y) => y.tokens - x.tokens),
    flagged: counted.length > 0,
    // A split leaves the old file in place and puts the moved code in a new one.
    splitOut: counted.some((m) => !m.fromDeleted && m.toNew && m.toShare >= SPLIT_SHARE),
  };
}

const git = (cwd, args) => {
  try {
    return execFileSync("git", args, { cwd, encoding: "utf8", maxBuffer: 512 * 1024 * 1024 });
  } catch (err) {
    // `git diff --no-index` exits 1 when the files differ.
    if (err.status === 1 && typeof err.stdout === "string") return err.stdout;
    throw err;
  }
};

/** Removed and added lines of one before/after pair of files on disk (before may be null for a new file). */
export function filePair(before, after, path) {
  if (!before) {
    const text = readFileSync(after, "utf8");
    return { path, oldPath: null, isNew: true, removed: [], added: text.split("\n") };
  }
  const [f] = parseUnifiedDiff(git(process.cwd(), ["diff", "--no-index", "--no-color", "-U0", before, after]).replace(/^diff --git a\/.+ b\/.+$/m, `diff --git a/${path} b/${path}`));
  return f ? { ...f, path, oldPath: path, isNew: false } : { path, oldPath: path, isNew: false, removed: [], added: [] };
}

/** Diff of a repository between two commits, renames detected (git's default 50% similarity). */
export function repoDiff(dir, base, head) {
  return parseUnifiedDiff(git(dir, ["diff", "--no-color", "-U0", "-M", "--no-ext-diff", base, head]));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [mode, ...args] = process.argv.slice(2);
  if (mode === "files") {
    const sep = args.indexOf("--");
    const [before, path] = args.slice(0, sep);
    const after = args.slice(sep + 1);
    const files = [];
    for (let i = 0; i < after.length; i += 2) files.push(i === 0 ? filePair(before, after[i], path) : filePair(null, after[i], after[i + 1]));
    if (after[1] !== path) throw new Error("the first after-file must have the before-file's path");
    console.log(JSON.stringify(detectMoves(files)));
  } else if (mode === "git") {
    const [dir, base, head] = args;
    console.log(JSON.stringify(detectMoves(repoDiff(dir, base, head))));
  } else {
    throw new Error("usage: node move-detect.mjs files <before> <path> -- <after> <path> [...] | git <dir> <base> <head>");
  }
}
