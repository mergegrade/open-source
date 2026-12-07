# M2 refit with prior activity: results

1610 files, 306 with a fix commit in the 90 days after 2026-06-01 (outcome as in results.md). Activity is now the commits that touched the file in the 90 days **before** grading, which a reviewer can see when the PR opens.

Odds ratio of a fix per 10 points of total score, repository held fixed (below 1 means higher scores, fewer fixes):

| Controls | Odds ratio (95% CI), p |
|---|---|
| none | 0.45 (0.38–0.53), p 0.000 |
| log lines + log commits in the same 90 days as the outcome (M2, published) | 1.22 (0.95–1.55), p 0.114 |
| log lines + log commits in the 90 days before grading | 1.02 (0.80–1.31), p 0.871 |
| log commits in the 90 days before grading only (no size) | 0.63 (0.52–0.77), p 0.000 |

Adding the score to size and prior activity: likelihood-ratio χ² 0.03 on 1 df, p 0.871.

5-fold cross-validated AUC as blocks are added:

- repository only: 0.828
- + log lines: 0.913
- + log prior-90-day commits: 0.933
- + total score: 0.932
