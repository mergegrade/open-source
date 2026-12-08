// The fix prompt: text to paste into Claude Code or Cursor. Clef returns scores without
// reasons, so each point pairs the rubric's anchor for the file's current level with the
// anchor to reach, and adds the analyzer's line-level findings (ESLint for TypeScript and
// JavaScript, ruff and measure.py for Python) as evidence where a rule maps to the criterion.
// Anchors are worded for the file's language; the evidence comes from ./evidence. A file that
// misses the required gate gets a section too, with the bar it must reach, even when it
// scores 70 to 84 (D-101): a check that blocks a merge always says how to unblock it.
import type { Issue } from "../scoring/engine";
import { languageOf, type Language } from "../scoring/language";
import { LLM_CRITERIA, anchorsFor, grade, type Criterion, type LlmCriterion, type LlmCriterionSpec } from "../scoring/rubric";
import { evidenceFor, issuesByCriterion } from "./evidence";
import type { GateMiss } from "./gate";
import { CRITERION_NAMES, fmt } from "./names";
import { needsAttention, scoredFiles, type FileOutcome, type ScoredFile } from "./score";

/** Criteria under this are worth a point in the prompt; 3.5 sits between anchors 3 and 5. A
 *  point counts as addressed once its criterion reaches it (src/points/outcome.ts, D-116). */
export const POINT_BELOW = 3.5;

/** A file with no criterion under 3.5 (one in the 70s or 80s that misses the gate) still gets
 *  its lowest criteria under the top anchor, so the prompt always says what to raise. */
// Lowest first; on a tie, criteria with line-level evidence, then the heavier ones.
function proc(f: ScoredFile, m: Map<Criterion, Issue[]>): LlmCriterionSpec[] {
  let r = LLM_CRITERIA.filter((c) => (f.criteria?.[c.id] ?? 5) < 3.5);
  if (r.length) {
    r.sort((a, b) => (f.criteria?.[a.id] ?? 5) - (f.criteria?.[b.id] ?? 5) || Number(m.has(b.id)) - Number(m.has(a.id)) || b.weight - a.weight);
    return r.slice(0, 5);
  } else {
    r = LLM_CRITERIA.filter((c) => (f.criteria?.[c.id] ?? 5) < 5);
    r.sort((a, b) => (f.criteria?.[a.id] ?? 5) - (f.criteria?.[b.id] ?? 5) || Number(m.has(b.id)) - Number(m.has(a.id)) || b.weight - a.weight);
    return r.slice(0, 5);
  }
}

/** One point of the prompt as data (D-116): which file and criterion, the score it had, its
 *  place in the prompt (1 first), how many evidence lines backed it, and whether the file is
 *  there because the required gate blocks it. */
export interface PromptPoint {
  path: string;
  criterion: LlmCriterion;
  value: number;
  rank: number;
  evidence: number;
  gate: boolean;
}

/** The files a prompt covers, lowest score first: those that need attention or miss the
 *  required gate (a PR), or the lowest-scoring files whatever their score (the repository page,
 *  which always has a next step to offer). */
export function fixPrompt(files: FileOutcome[], pick: "attention" | "lowest" = "attention", misses: readonly GateMiss[] = []): string | null {
  const m = new Map(misses.map((x) => [x.path, x]));
  const arr: ScoredFile[] = [];
  for (const x of scoredFiles(files)) {
    if (pick !== "lowest") {
      if (needsAttention(x)) {
        arr.push(x);
      } else {
        if (m.has(x.path)) {
          arr.push(x);
        }
      }
    } else {
      arr.push(x);
    }
  }
  arr.sort((a, b) => a.score - b.score);
  if (arr.length) {
    let s = "Improve the code quality of the files below without changing their behaviour. For each point, the rubric level the file is at now is followed by the level to reach.\n\n";
    for (const x of arr.slice(0, 5)) {
      // A file's part of the prompt: its heading, the gate's bar when it blocks the merge, its points
      // lowest first, and a split hint when it is over the length limit.
      const tmp = issuesByCriterion(x.issues);
      const l: Language = languageOf(x.path) ?? "javascript";
      s += `${x.path} (${grade(x.score)} ${fmt(x.score)})\n`;
      const d = m.get(x.path);
      if (d) {
        s += `- Gate: reach ${fmt(d.required)} (${d.why}).\n`;
      }
      for (const c of proc(x, tmp)) {
        // pointsFor only returns criteria the file was scored on, so the value is there.
        const v = x.criteria?.[c.id] ?? 5;
        const e = evidenceFor(c, x, tmp, l);
        // One point: where the file is on the criterion, where to get to, and the lines that show it.
        if (e.length) {
          // The anchor nearest a 1-5 score: levels 1, 3 and 5 cover below 2, 2 to 4, and 4 up.
          s += `- ${CRITERION_NAMES[c.id]} (${fmt(v)}/5). Now: ${anchorsFor(c, l)[v < 2 ? 0 : v < 4 ? 1 : 2]} Aim for: ${anchorsFor(c, l)[2]} Evidence: ${e.join("; ")}.\n`;
        } else {
          s += `- ${CRITERION_NAMES[c.id]} (${fmt(v)}/5). Now: ${anchorsFor(c, l)[v < 2 ? 0 : v < 4 ? 1 : 2]} Aim for: ${anchorsFor(c, l)[2]}\n`;
        }
      }
      if ((x.criteria?.file_length ?? 5) < 5) s += `- File length: ${x.lines} non-blank lines; split it to 400 or fewer.\n`;
      s += "\n";
    }
    return s.trim();
  } else {
    return null;
  }
}

/** The points fixPrompt writes for a PR, in the same order, as data for measuring which ones
 *  get fixed. The file-length hint is not a point: it is a fixed rule, not a judgment. */
export function promptPoints(files: FileOutcome[], misses: readonly GateMiss[] = []): PromptPoint[] {
  const res: PromptPoint[] = [];
  const m = new Map(misses.map((x) => [x.path, x]));
  const arr = scoredFiles(files).filter((x) => needsAttention(x) || m.has(x.path));
  arr.sort((a, b) => a.score - b.score);
  for (const x of arr.slice(0, 5)) {
    const tmp = issuesByCriterion(x.issues);
    const l = languageOf(x.path) ?? "javascript";
    for (const c of proc(x, tmp)) {
      const n = evidenceFor(c, x, tmp, l).length;
      res.push({ path: x.path, criterion: c.id, value: x.criteria?.[c.id] ?? 5, rank: res.length + 1, evidence: n, gate: m.get(x.path) !== undefined });
    }
  }
  return res;
}
