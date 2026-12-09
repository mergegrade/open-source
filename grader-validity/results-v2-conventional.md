# V2 results (fallback: conventional refactor commits)

> Preregistered fallback, used only if the label audit falls below 85%; computed now for the record.

Pairs with both sides scored: 86 (of 86), refactor commits 78.

## Primary

- Score rose (Δ > 0): refactors 65.1%, controls 55.8%; difference 9.3 points, 95% CI -4.9 to 23.9 (bootstrap over refactor commits, 2000).
- **Verdict: inconclusive** (pass: refactor share ≥ 65%, difference ≥ 15 points, CI lower bound > 0; no effect: CI within ±5).

## Secondary

- Mean Δ: refactors 0.91, controls 0.28.
- OLS Δ ~ refactor + log(after/before lines) + changed share + Python, commit-clustered: refactor 0.03 points (SE 0.36, 95% CI -0.67 to 0.73).

| language | pairs | refactor rose | control rose | refactor mean Δ | control mean Δ |
|---|---|---|---|---|---|
| javascript | 80 | 65.0% | 57.5% | 0.90 | 0.36 |
| python | 6 | 66.7% | 33.3% | 1.05 | -0.72 |

Criteria, mean change (refactor vs control), largest refactor advantage first:

| criterion | refactor | control |
|---|---|---|
| dead_code | 0.09 | -0.02 |
| analysability | 0.05 | -0.02 |
| cohesion | 0.02 | -0.02 |
| testability | 0.04 | 0.02 |
| naming | 0.02 | 0.01 |
| types | 0.03 | 0.06 |
| comments | 0.02 | 0.05 |
| error_handling | 0.02 | 0.06 |
