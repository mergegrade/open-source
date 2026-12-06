# MergeGrade score validity study: results

1610 files in 28 repositories, graded as of 2026-06-01; outcome: a commit whose message matches `\b(fix(e[sd])?|bug(s|fix)?|revert(s|ed)?|hotfix)\b` touched the file in the next 90 days.

| Score quartile | Scores | Files | With a fix | Rate |
|---|---|---:|---:|---:|
| Q1 (lowest) | 29.4–65.8 | 408 | 147 | 36.0% |
| Q2 | 66.0–73.6 | 404 | 90 | 22.3% |
| Q3 | 73.8–81.1 | 398 | 44 | 11.1% |
| Q4 (highest) | 81.3–91.5 | 400 | 25 | 6.3% |

Relative risk, lowest vs highest quartile: **5.76** (95% CI 3.86–8.61).

Logistic regression with repository fixed effects (odds ratios; below 1 means higher scores, fewer fixes):

- score alone, per 10 points: 0.45 (95% CI 0.38–0.53)

Holding file size and activity:

- per 10 points of score: 1.22 (95% CI 0.95–1.55)
- per e-fold of lines: 2.55 (95% CI 2.09–3.13)
- per e-fold of other commits: 4.21 (95% CI 2.88–6.17)

Other commits are counted in the same 90 days as the outcome, so this model is a strict test: a file must be both edited and fixed more than its size and activity predict.
