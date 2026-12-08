# MergeGrade criteria validity study (M2b): results

1610 of 1610 files have cached criterion judgments and prior activity (1610 with judgments). Outcome as in results.md: a fix commit touched the file in the 90 days after 2026-06-01.

Odds ratio of a fix per criterion point (1–5), holding log lines, log prior-90-day commits and the repository. **Below 1 means files that score higher on the criterion get fixed less.** Hypotheses (named before analysis) are marked ★; p-values are Holm-adjusted over the nine criteria.

| Criterion | Files | Odds ratio (95% CI) | p | Holm p | Same-window control | Confidence ≥ 0.5 | JS/TS | Python |
|---|---:|---|---:|---:|---|---|---|---|
| ★ error_handling | 1610 | 0.82 (0.60–1.11) | 0.188 | 1.000 | 1.03 (0.76–1.38) | 0.28 (0.01–10.45) | 0.80 (0.57–1.13) | 0.85 (0.44–1.65) |
| ★ analysability | 1610 | 0.81 (0.56–1.18) | 0.273 | 1.000 | 0.83 (0.58–1.19) | – | 0.74 (0.48–1.14) | 1.18 (0.53–2.62) |
| ★ cohesion | 1610 | 1.13 (0.69–1.84) | 0.630 | 1.000 | 1.84 (1.14–2.97) | – | 1.11 (0.64–1.93) | 1.34 (0.44–4.10) |
| ★ testability | 1610 | 1.08 (0.84–1.39) | 0.554 | 1.000 | 1.25 (0.97–1.59) | – | 0.94 (0.70–1.26) | 1.84 (1.06–3.21) |
| naming | 1610 | 1.97 (0.93–4.16) | 0.075 | 0.678 | 2.73 (1.33–5.61) | – | 1.47 (0.68–3.20) | 11.01 (1.31–92.39) |
| comments | 1610 | 1.02 (0.67–1.54) | 0.937 | 1.000 | 1.24 (0.83–1.86) | – | 0.81 (0.51–1.27) | 3.56 (1.20–10.54) |
| dead_code | 1610 | 1.24 (0.88–1.74) | 0.211 | 1.000 | 1.41 (1.01–1.97) | 5.92 (0.20–176.59) | 1.01 (0.70–1.46) | 2.96 (1.27–6.90) |
| types | 1610 | 0.95 (0.69–1.32) | 0.767 | 1.000 | 1.01 (0.73–1.39) | – | 0.87 (0.61–1.22) | 1.92 (0.78–4.74) |
| unchecked_casts | 1610 | 0.94 (0.78–1.13) | 0.485 | 1.000 | 0.94 (0.79–1.13) | 0.94 (0.78–1.13) | 0.97 (0.77–1.23) | 0.86 (0.64–1.16) |

A dash means the subset had fewer than 100 files or 20 fixes (or non-fixes) to fit. Most judgments carry a confidence below 0.5, so that column is thin; unchecked_casts is counted by rule and has no confidence.

Mean of the nine criteria (the score without file length), same controls: 0.96 (0.54–1.73), p 0.903.

All nine criteria together against size and prior activity alone (1610 files with every criterion): likelihood-ratio χ² 14.6 on 9 df, p 0.103; 5-fold cross-validated AUC 0.933 → 0.932.
