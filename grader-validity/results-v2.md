# V2 results

> **Superseded by the audit.** The label audit (Aside, run by the user, 2026-12-09 16:41 KST,
> `v2-audit-result.csv`) confirmed 15 of 40 refactors (37.5%, threshold 85%), so by the
> preregistration this analysis does not stand; the fallback (`results-v2-conventional.md`,
> inconclusive) is the V2 result. Kept for the record.

Pairs with both sides scored: 143 (of 143), refactor commits 122.

## Primary

- Score rose (Δ > 0): refactors 71.3%, controls 48.3%; difference 23.1 points, 95% CI 12.1 to 34.3 (bootstrap over refactor commits, 2000).
- **Verdict: pass** (pass: refactor share ≥ 65%, difference ≥ 15 points, CI lower bound > 0; no effect: CI within ±5).

## Secondary

- Mean Δ: refactors 1.13, controls 0.04.
- OLS Δ ~ refactor + log(after/before lines) + changed share + Python, commit-clustered: refactor 0.60 points (SE 0.25, 95% CI 0.12 to 1.09).

| language | pairs | refactor rose | control rose | refactor mean Δ | control mean Δ |
|---|---|---|---|---|---|
| javascript | 110 | 66.4% | 46.4% | 1.05 | 0.06 |
| python | 33 | 87.9% | 54.5% | 1.38 | -0.06 |

Criteria, mean change (refactor vs control), largest refactor advantage first:

| criterion | refactor | control |
|---|---|---|
| dead_code | 0.08 | -0.01 |
| analysability | 0.06 | -0.02 |
| testability | 0.05 | 0.00 |
| types | 0.04 | 0.01 |
| cohesion | 0.03 | -0.00 |
| naming | 0.04 | 0.02 |
| error_handling | 0.02 | 0.01 |
| comments | 0.03 | 0.05 |
