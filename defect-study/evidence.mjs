// Evidence for re-judging G1 `bug` labels (2026-12-07). Judging from the fix patch alone could not
// tell whether a pull request's line caused the defect or only touched that line (Aside agreed
// with 2 of 6 `bug` verdicts). These pure helpers pull out what tells the two apart: the pull
// request's own hunk around the matched lines, whether the pull request merely moved or rewrapped
// a line that already existed, and the issues a fix names. 5-evidence.mjs does the I/O.
import { patchLines } from "./szz.mjs";

/** Whitespace-free form of a line, so a moved or re-indented line still matches. */
const squash = (line) => line.replace(/\s+/g, "");

/** The hunks of a unified diff that add any of `lines` (trimmed), each cut to `maxLines`. */
export function hunksWith(patch, lines, maxLines = 40) {
  const wanted = new Set(lines);
  const hunks = String(patch ?? "").split(/\n(?=@@ )/);
  return hunks
    .filter((h) => h.split("\n").some((l) => l.startsWith("+") && wanted.has(l.slice(1).trim())))
    .map((h) => h.split("\n").slice(0, maxLines).join("\n"));
}

/** Matched lines the pull request also removed in the same file (ignoring whitespace): it moved,
 *  re-indented or rewrapped them, so the code was there before it. */
export function preexisting(prPatch, lines) {
  const removed = new Set(patchLines(prPatch, "-").map(squash));
  return lines.filter((line) => removed.has(squash(line)));
}

/** Issue and pull request numbers a commit message names (#123, GH-123, GH#123), in order. */
export function issueRefs(message) {
  const refs = [...String(message).matchAll(/(?:GH-?|#)(\d{2,7})\b/g)].map((m) => Number(m[1]));
  return [...new Set(refs)];
}

/** Issue numbers a pull request body closes (fixes/closes/resolves #123), in order. */
export function closingRefs(body) {
  const refs = [...String(body ?? "").matchAll(/\b(?:fix(?:e[sd])?|close[sd]?|resolve[sd]?)\s*:?\s+(?:[\w.-]+\/[\w.-]+)?#(\d{1,7})\b/gi)].map((m) => Number(m[1]));
  return [...new Set(refs)];
}

/** Whether a label name marks a defect (bug, regression, crash, defect), but not "not a bug". */
export const isBugLabel = (name) => /bug|regression|defect|crash/i.test(name) && !/not[\s-]*a[\s-]*bug|non[\s-]*bug/i.test(name);
