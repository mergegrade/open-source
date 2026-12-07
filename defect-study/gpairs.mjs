// Shared pure helpers for the paired ground truth G2 and G3 (PREREGISTRATION.md, "G2 and G3"):
// unified-diff hunks, added lines with their line numbers, and the language of a path.
import { isCodePath, isTestPath } from "./szz.mjs";

const JS = /\.(m?[jt]sx?|cjs|[mc]ts)$/i;
const PY = /\.py$/i;

/** "js", "py" or null for a path G2/G3 can mutate or check. */
export const language = (path) => (PY.test(path) ? "py" : JS.test(path) ? "js" : null);

/** Test and fixture code that szz.mjs's test rule misses, and vendored or minified files: not the
 *  pull request's own logic, so not G2 sites (judged invalid in the first G2 build). */
const NOT_LOGIC = /(^|\/)(integration|e2e|__fixtures__|fixtures?|vendor(ed)?|third_party|asv_bench|bench(?:marks?|marking)?|perf)\/|(^|\/)(eslint\.config\.[cm]?[jt]s|\.eslintrc(\.[cm]?[jt]s|\.json)?)$|(^|\/)fixtures?\.[cm]?[jt]sx?$|-test\.[cm]?[jt]sx?$|\.test-d\.tsx?$|\.min\.js$|@\d[^/]*\.js$/i;

/** Non-test source files, the ones the size limit and mutations count. */
export const isSource = (path) => isCodePath(path) && !isTestPath(path) && !NOT_LOGIC.test(path) && language(path) !== null;

/** split.csv rows as repo → "dev" | "test"; the file has CRLF endings that readCsv keeps. */
export function splitSets(rows) {
  return new Map(rows.map((r) => {
    const entry = Object.fromEntries(Object.entries(r).map(([k, v]) => [k.trim(), String(v).trim()]));
    return [entry.repo, entry.set];
  }));
}

/** A unified diff as hunks: { oldStart, oldLen, newStart, newLen, lines } (lines keep +, -, space). */
export function hunks(patch) {
  const out = [];
  for (const line of String(patch ?? "").split("\n")) {
    const head = line.match(/^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/);
    if (head) {
      out.push({ oldStart: +head[1], oldLen: head[2] === undefined ? 1 : +head[2], newStart: +head[3], newLen: head[4] === undefined ? 1 : +head[4], header: line, lines: [] });
    } else if (out.length && /^[ +\-\\]/.test(line)) {
      out.at(-1).lines.push(line);
    }
  }
  return out;
}

/** The lines a patch adds, each with its line number in the new file: { line, text }. */
export function addedLines(patch) {
  const out = [];
  for (const h of hunks(patch)) {
    let n = h.newStart;
    for (const l of h.lines) {
      if (l.startsWith("+")) out.push({ line: n++, text: l.slice(1) });
      else if (l.startsWith(" ")) n++;
    }
  }
  return out;
}

/** Changed (+ and -) lines of a patch. */
export const changedCount = (patch) => String(patch ?? "").split("\n").filter((l) => /^[+-]/.test(l) && !/^(\+\+\+|---)/.test(l)).length;

/** Changed lines across a pull request's non-test source files. */
export const sourceChanged = (files) => files.filter((f) => isSource(f.filename)).reduce((n, f) => n + changedCount(f.patch), 0);

/** A patch with its added line `line` (new-file number) replaced by `text`, or removed when `text`
 *  is null. The hunk header is rewritten so the patch stays valid. */
export function replaceAdded(patch, line, text) {
  const hs = hunks(patch);
  let edited = -1;
  for (const [k, h] of hs.entries()) {
    let n = h.newStart;
    for (let i = 0; i < h.lines.length; i++) {
      const l = h.lines[i];
      if (l.startsWith("+")) {
        if (n === line) {
          if (text === null) {
            h.lines.splice(i, 1);
            h.newLen -= 1;
          } else h.lines[i] = "+" + text;
          edited = k;
          break;
        }
        n++;
      } else if (l.startsWith(" ")) n++;
    }
    if (edited >= 0) break;
  }
  if (edited < 0) throw new Error(`no added line ${line} in patch`);
  // A removed line moves every later hunk's new-file start up by one.
  return hs
    .flatMap((h, k) => {
      const start = text === null && k > edited ? h.newStart - 1 : h.newStart;
      return [`@@ -${h.oldStart},${h.oldLen} +${start},${h.newLen} @@${h.header.replace(/^@@[^@]*@@/, "")}`, ...h.lines];
    })
    .join("\n");
}

/** Replace line `line` (1-based) of a file's text by `text`, or remove it when `text` is null. */
export function replaceFileLine(content, line, text) {
  const lines = content.split("\n");
  if (line < 1 || line > lines.length) throw new Error(`line ${line} outside the file`);
  if (text === null) lines.splice(line - 1, 1);
  else lines[line - 1] = text;
  return lines.join("\n");
}
