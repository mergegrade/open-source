# V2 results (fallback: conventional refactor commits)

> **This is the V2 result.** The label audit confirmed 15 of 40 refactors (37.5% < 85%), so the
> preregistered fallback applies. Note that the audit also confirmed only 9 of the 22 audited
> items whose subject begins with `refactor`, so this fallback's label is weak too.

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

## Exploratory (after the audit, not preregistered)

Within the 40 audited refactors, by the reviewer's label: confirmed behaviour-preserving
refactors (Y, 15) rose in 14 (93%), mean Δ +2.13; the others (N, 25) rose in 18 (72%), mean
Δ +1.26. Matched controls overall rose in 48%. Too few for a test; a confirmation would need
the label checked on every refactor before scoring is looked at again (a new preregistration).
