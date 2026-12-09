# V2b results (labelled refactors)

Pairs with both sides scored: 61 (of 61), refactor commits 57.

## Primary

- Score rose (Δ > 0): refactors 72.1%, controls 55.7%; difference 16.4 points, 95% CI -1.7 to 34.4 (bootstrap over refactor commits, 2000).
- **Verdict: inconclusive** (pass: refactor share ≥ 65%, difference ≥ 15 points, CI lower bound > 0; no effect: CI within ±5).

## Secondary

- Mean Δ: refactors 1.41, controls 0.29.
- OLS Δ ~ refactor + log(after/before lines) + changed share + Python, commit-clustered: refactor 0.73 points (SE 0.51, 95% CI -0.27 to 1.72).

| language | pairs | refactor rose | control rose | refactor mean Δ | control mean Δ |
|---|---|---|---|---|---|
| javascript | 50 | 70.0% | 54.0% | 1.54 | 0.37 |
| python | 11 | 81.8% | 63.6% | 0.84 | -0.07 |

Criteria, mean change (refactor vs control), largest refactor advantage first:

| criterion | refactor | control |
|---|---|---|
| types | 0.19 | 0.04 |
| analysability | 0.05 | -0.01 |
| dead_code | 0.05 | 0.02 |
| cohesion | 0.01 | -0.01 |
| naming | 0.04 | 0.02 |
| testability | 0.04 | 0.02 |
| error_handling | 0.03 | 0.02 |
| comments | 0.01 | 0.08 |
