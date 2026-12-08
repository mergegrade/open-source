// E3's analysis, pure: do pull requests that change logic without changing a test induce bugs
// more often than pull requests of the same size? Labels come from the checked SZZ candidates.
import { logistic, normalPValue } from "../validity-study/stats.mjs";

/** "bug" when a checked candidate is a real defect, "clean" when SZZ found no fix on the pull
 *  request's lines at all, null when its only candidates were judged not to be defects (left out,
 *  as preregistered: a fix did touch its lines, so it is neither). */
export function prLabel(pr, verdicts) {
  if (Number(pr.candidates) === 0) return "clean";
  return verdicts.get(`${pr.repo}#${pr.pr}`)?.includes("bug") ? "bug" : null;
}

/** Each pull request's candidate verdicts, keyed repo#pr. */
export function verdictsByPr(labels) {
  const map = new Map();
  for (const l of labels) {
    const key = `${l.repo}#${l.pr}`;
    map.set(key, [...(map.get(key) ?? []), l.verdict]);
  }
  return map;
}

/** Labelled pull requests with E3's predictors as numbers. Only pull requests that change logic
 *  can be flagged or not, so the others are left out. */
export function toStudyPrs(prRows, labels) {
  const verdicts = verdictsByPr(labels);
  return prRows.flatMap((r) => {
    const label = prLabel(r, verdicts);
    if (!label || Number(r.logicFiles) === 0) return [];
    return [{ repo: r.repo, bug: label === "bug" ? 1 : 0, untested: Number(r.untested), logChanged: Math.log1p(Number(r.changed)), logFiles: Math.log1p(Number(r.files)), insider: Number(r.insider) }];
  });
}

/** Repository indicators for the repositories that have both outcomes; the others carry no
 *  information within a repository and would make the fit diverge. */
function repoColumns(prs) {
  const both = [...new Set(prs.map((p) => p.repo))].filter((repo) => new Set(prs.filter((p) => p.repo === repo).map((p) => p.bug)).size === 2);
  const kept = prs.filter((p) => both.includes(p.repo));
  return { kept, columns: (p) => both.slice(1).map((repo) => (p.repo === repo ? 1 : 0)) };
}

/** Odds ratio of a bug for a flagged pull request, controlling size, file count, insider and
 *  repository. */
export function untestedEffect(prs) {
  const { kept, columns } = repoColumns(prs);
  const fit = logistic(kept.map((p) => [p.untested, p.logChanged, p.logFiles, p.insider, ...columns(p)]), kept.map((p) => p.bug));
  const { coef, se } = fit[1];
  return { n: kept.length, bugs: kept.filter((p) => p.bug).length, or: Math.exp(coef), low: Math.exp(coef - 1.96 * se), high: Math.exp(coef + 1.96 * se), p: normalPValue(coef / se) };
}

const rate = (prs) => `${prs.filter((p) => p.bug).length}/${prs.length} (${((100 * prs.filter((p) => p.bug).length) / Math.max(1, prs.length)).toFixed(1)}%)`;
const verdict = (e) => (e.or >= 1.5 && e.p < 0.05 ? "supported: confirm on a new sample" : e.or < 1.2 ? "stop (OR below 1.2)" : "inconclusive");

export function e3Markdown(prs) {
  const e = untestedEffect(prs);
  return [
    "# E3: behaviour change without a test change",
    "",
    `Bug rate, flagged: ${rate(prs.filter((p) => p.untested))}; not flagged: ${rate(prs.filter((p) => !p.untested))}.`,
    "",
    `Logistic (log size, log files, insider, repository): OR ${e.or.toFixed(2)} (${e.low.toFixed(2)}–${e.high.toFixed(2)}), p ${e.p.toFixed(3)}, n ${e.n}, bugs ${e.bugs}.`,
    "",
    `Preregistered reading: ${verdict(e)}.`,
    "",
  ].join("\n");
}
