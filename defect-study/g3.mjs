// G3, real defects as before/after pairs (PREREGISTRATION.md, "G2 and G3"), pure logic: which of a
// fix's hunks correct lines the pull request wrote, and that correction applied to the pull
// request's head. 10-g3-build.mjs does the I/O.
import { hunks } from "./gpairs.mjs";
import { patchLines, significant } from "./szz.mjs";

const squash = (line) => line.replace(/\s+/g, "");
const MAX_CHANGE = 30;

/** The fix's hunks that remove at least one line the pull request added. */
export function regionHunks(prPatch, fixPatch) {
  const added = new Set(patchLines(prPatch, "+"));
  return hunks(fixPatch).filter((h) => h.lines.some((l) => l.startsWith("-") && added.has(significant(l.slice(1)))));
}

/** Why a region cannot make a clean pair, or null when it can. Every significant line the fix
 *  removes there must be one the pull request added and did not merely move, and the change must
 *  be small. */
export function regionProblem(prPatch, region) {
  if (!region.length) return "no fix hunk removes a line the pull request added";
  const added = new Set(patchLines(prPatch, "+").map(squash));
  const removedByPr = new Set(patchLines(prPatch, "-").map(squash));
  const removed = region.flatMap((h) => h.lines.filter((l) => l.startsWith("-")).map((l) => significant(l.slice(1))).filter(Boolean));
  if (removed.some((l) => !added.has(squash(l)))) return "the fix also changes lines the pull request did not add";
  if (removed.some((l) => removedByPr.has(squash(l)))) return "the pull request only moved a line the fix changes";
  const size = region.reduce((n, h) => n + h.lines.filter((l) => /^[+-]/.test(l)).length, 0);
  if (size > MAX_CHANGE) return `the fix changes ${size} lines there (more than ${MAX_CHANGE})`;
  return null;
}

/** The text with each hunk's old side (context and removed lines) replaced by its new side. Each
 *  old side must occur exactly once, so the region is unchanged since the pull request; returns
 *  { text } or { problem }. */
export function applyHunks(text, region) {
  let lines = text.split("\n");
  for (const h of region) {
    const body = h.lines.filter((l) => !l.startsWith("\\"));
    const oldSide = body.filter((l) => !l.startsWith("+")).map((l) => l.slice(1));
    const newSide = body.filter((l) => !l.startsWith("-")).map((l) => l.slice(1));
    const at = [];
    for (let i = 0; i + oldSide.length <= lines.length; i++) {
      if (oldSide.every((l, k) => lines[i + k] === l)) at.push(i);
    }
    if (at.length !== 1) return { problem: at.length ? "the fix's context occurs more than once at the pull request's head" : "the fix does not apply with exact context at the pull request's head" };
    lines = [...lines.slice(0, at[0]), ...newSide, ...lines.slice(at[0] + oldSide.length)];
  }
  return { text: lines.join("\n") };
}
