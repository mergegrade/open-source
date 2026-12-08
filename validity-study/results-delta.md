# Score drops and later fixes (H6): results

448 files in 25 repositories, each with the first merged pull request that changed it after 2026-06-01, scored before and after that pull request. Outcome: a fix commit on the file in the 90 days after the merge. Raw fix rates: dropped ≥2 points 40.7% of 27, within ±2 56.2% of 379, rose ≥2 54.8% of 42.

Odds ratios hold log lines after, log churn of the change, log prior-90-day commits and the repository. **Above 1 means drops are followed by more fixes.** The first row was named as the primary test before analysis.

| Test | Files | Fixed | Odds ratio (95% CI) | p |
|---|---:|---:|---|---:|
| ★ Score change, per −10 points | 448 | 247 | 0.22 (0.04–1.26) | 0.089 |
| Dropped ≥2 points vs not | 448 | 247 | 0.61 (0.18–2.09) | 0.432 |
| Dropped ≥2 vs rose ≥2 points | 69 | 34 | 0.62 (0.06–7.01) | 0.702 |
| Score change, also holding the score before | 448 | 247 | 0.19 (0.03–1.08) | 0.061 |
