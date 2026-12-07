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

## Files with a full 90-day lookback

A file added during the prior window had fewer days to collect prior commits, so its prior churn is not comparable with an old file's. lookback.csv (step 17) marks the files that existed at their path when the window opened.

| Files | Count | With a fix | Rate |
|---|---:|---:|---:|
| full lookback, no prior commits | 1001 | 36 | 3.6% |
| full lookback, 1+ prior commits | 491 | 201 | 40.9% |
| added in the prior window | 118 | 69 | 58.5% |

Refit on the 1492 files with a full lookback (237 fixes):

- score per 10 points, holding log lines + log prior commits: 0.99 (0.76–1.28), p 0.941
- adding the score: likelihood-ratio χ² 0.01 on 1 df, p 0.942
- cross-validated AUC: repository 0.822 → + lines 0.917 → + prior commits 0.934 → + score 0.934
