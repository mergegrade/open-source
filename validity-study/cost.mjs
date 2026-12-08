// M2c's data and analysis, pure: does a low MergeGrade score make later changes to a file cost
// more? The unit is a merged pull request that touched graded files in the 90 days after grading;
// its cost is the time from opening to merge, the review discussion and the extra commits.
import { invert, normalPValue, solve } from "./stats.mjs";
import { fileKey } from "./study.mjs";

/** Accounts that count as the project's own people; anyone else is an outside contributor. */
const INSIDERS = new Set(["OWNER", "MEMBER", "COLLABORATOR"]);
const HOUR_MS = 3_600_000;

/** One prs.csv row from a GitHub pull request and the graded files it touched. */
export function prRow(repo, pr, touched) {
  return {
    repo,
    number: pr.number,
    hours: (Date.parse(pr.merged_at) - Date.parse(pr.created_at)) / HOUR_MS,
    changed: pr.additions + pr.deletions,
    files: pr.changed_files,
    commits: pr.commits,
    reviewComments: pr.review_comments,
    comments: pr.comments,
    insider: INSIDERS.has(pr.author_association) ? 1 : 0,
    bot: pr.user?.type === "Bot" ? 1 : 0,
    touched: [...touched].sort().join(" "),
  };
}

/** A pull request with what the model needs: the lowest score and mean log size among the graded
 *  files it touched (scores are looked up by repo and path), its size, and its costs. */
export function toPullRequests(prRows, scoreRows) {
  const graded = new Map(scoreRows.map((s) => [fileKey(s), { score: Number(s.score), lines: Math.max(1, Number(s.lines)) }]));
  return prRows
    .filter((r) => Number(r.bot) === 0)
    .flatMap((r) => {
      const files = String(r.touched).split(" ").map((path) => graded.get(fileKey({ repo: r.repo, path }))).filter(Boolean);
      if (files.length === 0) return [];
      return [{
        repo: r.repo,
        minScore: Math.min(...files.map((f) => f.score)),
        logFileLines: files.reduce((s, f) => s + Math.log(f.lines), 0) / files.length,
        logChanged: Math.log1p(Number(r.changed)),
        logFiles: Math.log1p(Number(r.files)),
        insider: Number(r.insider),
        logHours: Math.log1p(Math.max(0, Number(r.hours))),
        logDiscussion: Math.log1p(Number(r.reviewComments) + Number(r.comments)),
        logCommits: Math.log(Math.max(1, Number(r.commits))),
      }];
    });
}

/** Ordinary least squares with an intercept: each coefficient and its classical standard error. */
export function ols(predictors, outcomes) {
  const X = predictors.map((x) => [1, ...x]);
  const k = X[0].length;
  const xtx = Array.from({ length: k }, (_, a) => Array.from({ length: k }, (__, b) => X.reduce((s, x) => s + x[a] * x[b], 0)));
  const xty = Array.from({ length: k }, (_, a) => X.reduce((s, x, i) => s + x[a] * outcomes[i], 0));
  const beta = solve(xtx, xty);
  const residual = X.reduce((s, x, i) => s + (outcomes[i] - x.reduce((t, v, j) => t + v * beta[j], 0)) ** 2, 0);
  const sigma2 = residual / (X.length - k);
  const covariance = invert(xtx);
  return beta.map((coef, j) => ({ coef, se: Math.sqrt(sigma2 * covariance[j][j]) }));
}

export const OUTCOMES = [
  { key: "logHours", label: "Hours from opening to merge", primary: true },
  { key: "logDiscussion", label: "Review and discussion comments", primary: false },
  { key: "logCommits", label: "Commits in the pull request", primary: false },
];

/** Per outcome: the change per 10 score points of the lowest touched file, as a ratio of the
 *  outcome (exp of the log-scale coefficient), holding size, PR size, insider and repository. */
export function costEffects(prs) {
  const repos = [...new Set(prs.map((p) => p.repo))].sort();
  const X = prs.map((p) => [p.minScore / 10, p.logFileLines, p.logChanged, p.logFiles, p.insider, ...repos.slice(1).map((r) => (p.repo === r ? 1 : 0))]);
  return OUTCOMES.map((o) => {
    const [, perTen] = ols(X, prs.map((p) => p[o.key]));
    return { ...o, n: prs.length, ratio: Math.exp(perTen.coef), low: Math.exp(perTen.coef - 1.96 * perTen.se), high: Math.exp(perTen.coef + 1.96 * perTen.se), p: normalPValue(perTen.coef / perTen.se) };
  });
}

export function costMarkdown(prs) {
  const effects = costEffects(prs);
  const repos = new Set(prs.map((p) => p.repo)).size;
  return [
    "# MergeGrade maintenance-cost study (M2c): results",
    "",
    `${prs.length} merged pull requests (bots excluded) in ${repos} repositories that touched graded files in the 90 days after 2026-06-01.`,
    "",
    "Ratio of the outcome per 10 points of the lowest score among the graded files a pull request touched, holding the touched files' size, the pull request's size and file count, whether the author is a maintainer, and the repository. **Below 1 means changes to better-scored files cost less.** The first row was named as the primary outcome before analysis.",
    "",
    "| Outcome | PRs | Ratio per 10 points (95% CI) | p |",
    "|---|---:|---|---:|",
    ...effects.map((e) => `| ${e.primary ? "★ " : ""}${e.label} | ${e.n} | ${e.ratio.toFixed(2)} (${e.low.toFixed(2)}–${e.high.toFixed(2)}) | ${e.p < 0.001 ? "<0.001" : e.p.toFixed(3)} |`),
    "",
  ].join("\n");
}
