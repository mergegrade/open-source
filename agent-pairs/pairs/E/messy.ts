// The text a pull request shows: the check run's title, summary and text, and the one PR
// comment (found again later by its hidden marker). This file decides what goes where and in
// what order; each part's wording lives in its own module (readiness box, gate line, flagged
// list, tests and repository lines, fix prompt, share links). The tests and repository types
// are re-exported here because callers import them with the rest of the PR view.
import { RUBRIC_VERSION, LLM_CRITERIA, grade } from "../scoring/rubric";
import { flaggedSection, type FlaggedPoint } from "./flagged";
import { gateLine, type GateView } from "./gate";
import { loopData, loopDataComment } from "./loop-data";
import { CRITERION_NAMES, fmt, signed } from "./names";
import { fixPrompt } from "./prompt";
import { readiness, readinessBlock, readinessTitle } from "./readiness";
import { reviewerBrief } from "./reviewer-brief";
import { shareDetails, type ShareContext } from "./share";
import { repoLine, testsLine, type PrTests, type RepoLine } from "./status-lines";
import { prScore, round1, type FileOutcome, type PrScore } from "./score";

export { testsLine, type PrTests, type RepoLine } from "./status-lines";

export const COMMENT_MARKER = "<!-- mergegrade:pr-comment -->";

export interface PrView {
  repo: string;
  baseRef: string;
  detailsUrl: string;
  /** The feedback form for this run; the comment links it for a grade that feels off. */
  feedbackUrl?: string;
  files: FileOutcome[];
  /** Changed source files beyond the per-run limit, not scored. */
  overflow: number;
  repoScore: RepoLine | null;
  tests: PrTests;
  /** The required gate's outcome (public repositories, or paid plans); absent or "off" when report-only. */
  gate?: GateView;
  /** A public repository's page on MergeGrade (/r/owner/repo), linked from the footer. */
  publicUrl?: string;
  /** Offers the comment's share links for an A or B grade (D-113); absent, none. */
  share?: ShareContext;
  /** The fix prompt's points with their Useful / Not useful links (D-117); absent, no list. */
  flagged?: readonly FlaggedPoint[];
}

export function checkTitle(s: PrScore, baseRef: string): string {
  if (s.score != null) {
    return `${s.grade} ${fmt(s.score)}${s.delta == null ? "" : ` · ${signed(s.delta)} vs ${baseRef}`}`;
  } else {
    return "No files could be scored";
  }
}

/** The PR comment. Order is what a reviewer needs first: the grade, whether it is ready for
 *  review (D-119), the files, the flagged
 *  points with their answer links (D-117), the gate, tests and repository, then the fix prompt
 *  and share links folded away. The marker on top lets the next push edit this comment. */
export function renderComment(view: PrView): string {
  const s = prScore(view.files);
  let str = "MergeGrade: no files could be scored";
  if (s.score != null) {
    str = `MergeGrade: ${s.grade} ${fmt(s.score)} / 100${s.delta == null ? "" : ` · ${signed(s.delta)} vs ${view.baseRef}`}`;
  }
  const a = [`${s.scored} file${s.scored === 1 ? "" : "s"} scored`];
  if (s.attention) a.push(`${s.attention} need${s.attention === 1 ? "s" : ""} attention`);
  if (s.unscored) a.push(`${s.unscored} not scored`);
  if (view.overflow) a.push(`${view.overflow} more over the ${view.files.length}-file limit`);
  // Lowest score first, so the files that need work lead. Unscored files sort first.
  // Past this, the table links to the dashboard; GitHub comments are limited to 65,536 characters.
  const tmp = [...view.files].sort((x, y) => (x.score ?? -1) - (y.score ?? -1));
  const t = [`| File | Grade | vs ${view.baseRef} | Weakest |`, "|---|---|---|---|"];
  for (let i = 0; i < tmp.length; i++) {
    if (i < 25) {
      const f = tmp[i]!;
      if (f.status === "scored" && f.score != null) {
        let v = "";
        if (f.base === null) {
          v = "new";
        } else {
          if (typeof f.base === "number") {
            v = signed(round1(f.score - f.base));
          }
        }
        let w = "";
        if (f.criteria) {
          const arr = LLM_CRITERIA.map((c) => [c.id, f.criteria![c.id]] as const).sort((x, y) => x[1] - y[1]);
          w = arr.slice(0, 2).map(([k, n]) => `${CRITERION_NAMES[k].toLowerCase()} ${fmt(n)}`).join(", ");
        }
        t.push(`| \`${f.path}\` | ${grade(f.score)} ${fmt(f.score)} | ${v} | ${w} |`);
      } else {
        t.push(`| \`${f.path}\` | not scored | | ${f.reason === "too_long" || f.reason === "truncated" ? "too long for the judge" : (f.reason ?? "")} |`);
      }
    }
  }
  if (tmp.length > 25) t.push(`| … ${tmp.length - 25} more in [details](${view.detailsUrl}) | | | |`);
  // The "For reviewers" box: whether the PR is ready (D-119) and the reviewer brief (D-120).
  const x = readinessBlock(readiness(view.files, view.gate), reviewerBrief(view));
  const out = [COMMENT_MARKER, `## ${str}`, `${a.join(" · ")} · [details](${view.detailsUrl})`, "", ...x, t.join("\n"), ""];
  out.push(...flaggedSection(view.flagged));
  // The gate's line followed by a blank one, or nothing when no gate applies. The blank line
  // matters: GitHub renders adjacent lines as one paragraph in some views.
  const g = gateLine(view.gate);
  if (g) {
    out.push(g, "");
  }
  out.push(testsLine(view.tests, view.baseRef), "", repoLine(view.repoScore));
  // The PR's fix prompt, the same in the comment and the check: files that need attention,
  // plus those a required gate blocks (D-101). Report-only and paid-only gates block nothing,
  // so they add no files.
  const p = fixPrompt(view.files, "attention", view.gate?.kind === "result" ? view.gate.result.misses : []);
  // The fix prompt folded under a summary, so a long prompt does not push the table off screen.
  if (p) {
    out.push("", "<details><summary>Fix prompt for your AI (Claude Code, Cursor)</summary>", "", "```text", p, "```", "</details>");
  }
  out.push(...shareDetails(s, view.baseRef, view.share), "");
  // Who graded it (every reader of a public PR sees where the grade comes from, D-77), then
  // report-only unless a required gate gave this check a result.
  out.push(`<sub>Graded by [MergeGrade](https://mergegrade.dev)${view.publicUrl ? ` · [This repository's grade](${view.publicUrl})` : ""}. ${view.gate?.kind === "result" ? "Required gate: this check passes or fails by .quality.yml." : "Report-only: this check never blocks merging."} Rubric ${RUBRIC_VERSION}: an AI model judges each file on fixed 1-3-5 anchors, cross-checked with ESLint.${view.feedbackUrl ? ` Grade feels off? [Tell us](${view.feedbackUrl}).` : ""}</sub>`);
  return out.join("\n");
}

/** The check run: the same table and gate as the comment, without the flagged list (a check's
 *  summary is not where people answer) and with the fix prompt and loop data as its text. */
export function renderCheck(view: PrView) {
  const s = prScore(view.files);
  const p = fixPrompt(view.files, "attention", view.gate?.kind === "result" ? view.gate.result.misses : []);
  const r = readiness(view.files, view.gate);
  const a = [`${s.scored} file${s.scored === 1 ? "" : "s"} scored`];
  if (s.attention) a.push(`${s.attention} need${s.attention === 1 ? "s" : ""} attention`);
  if (s.unscored) a.push(`${s.unscored} not scored`);
  if (view.overflow) a.push(`${view.overflow} more over the ${view.files.length}-file limit`);
  const out = [`${a.join(" · ")} · [details](${view.detailsUrl})`, "", ...readinessBlock(r, reviewerBrief(view))];
  const g = gateLine(view.gate);
  if (g) {
    out.push(g, "");
  }
  const tmp = [...view.files].sort((x, y) => (x.score ?? -1) - (y.score ?? -1));
  const t = [`| File | Grade | vs ${view.baseRef} | Weakest |`, "|---|---|---|---|"];
  for (let i = 0; i < tmp.length; i++) {
    if (i < 25) {
      const f = tmp[i]!;
      if (f.status === "scored" && f.score != null) {
        let v = "";
        if (f.base === null) {
          v = "new";
        } else {
          if (typeof f.base === "number") {
            v = signed(round1(f.score - f.base));
          }
        }
        let w = "";
        if (f.criteria) {
          const arr = LLM_CRITERIA.map((c) => [c.id, f.criteria![c.id]] as const).sort((x, y) => x[1] - y[1]);
          w = arr.slice(0, 2).map(([k, n]) => `${CRITERION_NAMES[k].toLowerCase()} ${fmt(n)}`).join(", ");
        }
        t.push(`| \`${f.path}\` | ${grade(f.score)} ${fmt(f.score)} | ${v} | ${w} |`);
      } else {
        t.push(`| \`${f.path}\` | not scored | | ${f.reason === "too_long" || f.reason === "truncated" ? "too long for the judge" : (f.reason ?? "")} |`);
      }
    }
  }
  if (tmp.length > 25) t.push(`| … ${tmp.length - 25} more in [details](${view.detailsUrl}) | | | |`);
  out.push(t.join("\n"), "", testsLine(view.tests, view.baseRef), "", repoLine(view.repoScore), "");
  out.push(`<sub>Graded by [MergeGrade](https://mergegrade.dev)${view.publicUrl ? ` · [This repository's grade](${view.publicUrl})` : ""}. ${view.gate?.kind === "result" ? "Required gate: this check passes or fails by .quality.yml." : "Report-only: this check never blocks merging."} Rubric ${RUBRIC_VERSION}: an AI model judges each file on fixed 1-3-5 anchors, cross-checked with ESLint.${view.feedbackUrl ? ` Grade feels off? [Tell us](${view.feedbackUrl}).` : ""}</sub>`);
  // The check's text: the fix prompt when there is one, then always the loop data, so the
  // mergegrade-fix skill can tell "done" from "nothing to read" (D-109). The data is an HTML
  // comment, invisible on GitHub.
  const data: string[] = [];
  if (p) {
    data.push("### Fix prompt for your AI", "", "```text", p, "```", "");
  }
  data.push(loopDataComment(loopData(view.files, view.gate, p !== null)));
  return { title: checkTitle(s, view.baseRef) + readinessTitle(r), summary: out.join("\n"), text: data.join("\n") };
}
