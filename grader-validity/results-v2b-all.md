# V2b sensitivity (all Y, incl. V2-audited)

Pairs with both sides scored: 72 (of 72), refactor commits 65.

## Primary

- Score rose (Δ > 0): refactors 76.4%, controls 52.8%; difference 23.6 points, 95% CI 7.1 to 40.0 (bootstrap over refactor commits, 2000).
- **Verdict: pass** (pass: refactor share ≥ 65%, difference ≥ 15 points, CI lower bound > 0; no effect: CI within ±5).

## Secondary

- Mean Δ: refactors 1.47, controls 0.09.
- OLS Δ ~ refactor + log(after/before lines) + changed share + Python, commit-clustered: refactor 1.09 points (SE 0.45, 95% CI 0.21 to 1.97).

| language | pairs | refactor rose | control rose | refactor mean Δ | control mean Δ |
|---|---|---|---|---|---|
| javascript | 57 | 73.7% | 49.1% | 1.60 | 0.07 |
| python | 15 | 86.7% | 66.7% | 0.97 | 0.19 |

Criteria, mean change (refactor vs control), largest refactor advantage first:

| criterion | refactor | control |
|---|---|---|
| types | 0.14 | 0.01 |
| analysability | 0.06 | -0.03 |
| dead_code | 0.04 | -0.00 |
| cohesion | 0.04 | -0.00 |
| testability | 0.04 | 0.02 |
| naming | 0.03 | 0.02 |
| error_handling | 0.03 | 0.03 |
| comments | 0.01 | 0.09 |
