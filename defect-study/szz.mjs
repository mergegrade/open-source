// Ground truth for the defect study (G1), pure logic. A pull request "induced" a bug when a later
// fix commit removed or rewrote a line that the pull request added. This is SZZ by line content
// instead of git blame, so it runs on the GitHub API alone; the candidates it finds are then
// checked one by one (labels.csv) before any of them counts. 2-szz.mjs does the I/O.
import { FIX_MESSAGE } from "../validity-study/study.mjs";

const CODE = /\.(m?[jt]sx?|cjs|py)$/i;
const TEST = /(^|\/)(tests?|__tests__|spec|testing)\/|\.(test|spec)\.[cm]?[jt]sx?$|(^|\/)test_[^/]*\.py$|_test\.py$|(^|\/)conftest\.py$/i;
/** Fix commits that only tidy up are not defect fixes. */
const NOT_A_DEFECT = /\b(typos?|docs?|documentation|lint|format(ting)?|prettier|changelog|readme|comments?)\b/i;
/** Lines this short or this generic match by accident in any later commit. */
const MIN_CHARS = 8;
const TRIVIAL = /^([{}()[\];,]+|(import|from|export)\b.*|\/\/.*|#.*|\/?\*.*|"""|'''|pass|return;?|else:?|try:?|\}\s*else\s*\{)$/;

export const isCodePath = (path) => CODE.test(path);
export const isTestPath = (path) => TEST.test(path);

/** A commit message that names a fix and is not only a typo, docs or style change. The first
 *  line decides: bodies often list unrelated "fix" notes. */
export function isDefectFix(message) {
  const subject = String(message).split("\n")[0];
  return FIX_MESSAGE.test(subject) && !NOT_A_DEFECT.test(subject);
}

/** A line's text with the indentation and trailing space removed, or "" when it is too short or
 *  too generic to identify where it came from. */
export function significant(text) {
  const line = text.trim();
  return line.length >= MIN_CHARS && !TRIVIAL.test(line) ? line : "";
}

/** The significant lines a unified diff patch adds ("+") or removes ("-"). */
export function patchLines(patch, sign) {
  if (!patch) return [];
  return patch
    .split("\n")
    .filter((l) => l.startsWith(sign) && !l.startsWith(sign.repeat(3)))
    .map((l) => significant(l.slice(1)))
    .filter(Boolean);
}

/** Lines the pull request added that the fix removed: the evidence that the pull request
 *  introduced what the fix changed. Each line is counted once. */
export function inducedLines(prPatch, fixPatch) {
  const added = new Set(patchLines(prPatch, "+"));
  return [...new Set(patchLines(fixPatch, "-"))].filter((line) => added.has(line));
}

/** The pull request's source files that SZZ follows: code, not tests, still present after it. */
export const followedFiles = (files) => files.filter((f) => isCodePath(f.filename) && !isTestPath(f.filename) && f.status !== "removed");
