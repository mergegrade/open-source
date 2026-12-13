# V2c results (V2's analysis, unchanged)

Pairs with both sides scored: 143 (of 143), refactor commits 118.

## Primary

- Score rose (Δ > 0): refactors 60.1%, controls 42.7%; difference 17.5 points, 95% CI 5.4 to 29.5 (bootstrap over refactor commits, 2000).
- **Verdict: inconclusive** (pass: refactor share ≥ 65%, difference ≥ 15 points, CI lower bound > 0; no effect: CI within ±5).

## Secondary

- Mean Δ: refactors 0.58, controls 0.02.
- OLS Δ ~ refactor + log(after/before lines) + changed share + Python, commit-clustered: refactor 0.07 points (SE 0.31, 95% CI -0.53 to 0.67).

| language | pairs | refactor rose | control rose | refactor mean Δ | control mean Δ |
|---|---|---|---|---|---|
| javascript | 123 | 58.5% | 42.3% | 0.37 | 0.01 |
| python | 20 | 70.0% | 45.0% | 1.86 | 0.11 |

Criteria, mean change (refactor vs control), largest refactor advantage first:

| criterion | refactor | control |
|---|---|---|
| analysability | 0.04 | -0.01 |
| cohesion | 0.02 | -0.01 |
| dead_code | 0.06 | 0.04 |
| testability | 0.02 | 0.00 |
| naming | 0.02 | 0.00 |
| types | -0.01 | -0.01 |
| comments | 0.02 | 0.03 |
| error_handling | 0.01 | 0.03 |

## V2c readings

- **Primary verdict: inconclusive.** Direction (secondary): confirmed.

| set | pairs | refactor commits | refactor rose | control rose | difference, points (95% CI) | verdict rule | direction |
|---|---|---|---|---|---|---|---|
| V2c, primary | 143 | 118 | 60.1% | 42.7% | 17.5 (5.4 to 29.5) | inconclusive | confirmed |
| V2c without split-outs (3 pairs out) | 140 | 116 | 59.3% | 42.1% | 17.1 (5.3 to 29.5) | inconclusive | confirmed |
| V2b and V2c pooled (descriptive) | 204 | 175 | 63.7% | 46.6% | 17.2 (6.9 to 27.1) | inconclusive | confirmed |

## Notes

- Preregistration: `V2C-PREREGISTRATION.md` with Amendments 1, 2 and 2a. Labels by Aside through the Aside CLI
  (V2b's question and rules); Aside agreed with V2's independent audit on 36/40 audited items (90.0%).
- Engine: mergegrade-app `main` 81171d0 run locally with `wrangler dev`; production was not called. Engine
  check 30/30 V2b versions within 0.1. Scoring cost US$0.55 for 286 file changes (both sides).
- The verdict is inconclusive only because the refactor share (60.1%) is below the 65% bar; the difference
  (17.5 points) and its CI's lower bound (5.4) meet theirs. The mean change is small (0.58 points), and with
  size and churn controlled the OLS refactor effect is 0.07 points (CI −0.53 to 0.67).
