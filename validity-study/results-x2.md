# X2 stage 1: do better-scored files make later changes narrower? Results

3255 change events on 594 graded files, first-parent commits from grading (≈2026-06-01) to 2026-11-28. Preregistered in X2-PREREGISTRATION.md.

Ratio of (1 + other source files changed in the same commit) per 10 score points, holding log lines (quadratic), prior-90-day commits, fix commit, author experience and the repository; 95% CI clustered by file. **Below 1 means changes to better-scored files touch fewer other files.**

| Model | Events | Files | Ratio (95% CI) | p |
|---|---:|---:|---|---:|
| ★ Primary: change breadth per 10 points | 3255 | 594 | 1.168 (1.060–1.286) | 0.002 |
| Full 90-day lookback only | 2974 | 525 | 1.166 (1.055–1.288) | 0.003 |
| Commits changing ≤ 30 files | 2454 | 521 | 1.148 (1.066–1.237) | 0.000 |
| Size cells (repository × size quintile) instead of the quadratic | 3255 | 594 | 1.150 (1.044–1.266) | 0.005 |
| JavaScript/TypeScript only | 1742 | 369 | 1.008 (0.937–1.085) | 0.821 |
| Python only | 1513 | 225 | 1.573 (1.231–2.011) | 0.000 |
| Secondary: lines changed in the file | 3255 | 594 | 0.815 (0.759–0.875) | 0.000 |

**Verdict (preregistered rule): wider changes.**

Added value, 5-fold CV by file: mean squared error 1.1426 without the score, 1.1425 with it (0.00% reduction).

## Exploratory (not preregistered for a verdict)

| Model | Events | Files | Ratio (95% CI) | p |
|---|---:|---:|---|---:|
| analysability (per 1 point, 1–5) | 3255 | 594 | 1.082 (0.958–1.222) | 0.207 |
| cohesion (per 1 point, 1–5) | 3255 | 594 | 1.531 (1.286–1.824) | 0.000 |
| testability (per 1 point, 1–5) | 3255 | 594 | 1.338 (1.200–1.492) | 0.000 |
