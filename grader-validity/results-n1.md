# N1 results: criterion changes above the invariance noise (exploratory)

As preregistered in `N1-PREREGISTRATION.md` (e9cf52e), run after DT's analysis was committed (c5fb3ab). No engine request. Thresholds from 216 V1 invariance variants (95th percentile of |Δ| against the original); V2c pairs 143 (refactor commits 118); bootstrap over refactor commits (2,000, seed 20261226).

## Thresholds (1–5 scale; total in points)

| cohesion | analysability | naming | error_handling | types | testability | comments | dead_code | file_length | unchecked_casts | total |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.10 | 0.10 | 0.10 | 0.10 | 0.10 | 0.10 | 0.10 | 0.10 | 0.30 | 0.00 | 1.70 |

## Refactor share − control share (percentage points, 95% CI)

| rule | difference |
|---|---|
| **N1**: (criteria up − criteria down) ≥ 1, all ten | +13.3 (+2.6 to +24.3) |
| B1: total Δ > 0 (V2c primary) | +17.5 (+6.2 to +29.6) |
| B2: total Δ > 1.70 | +8.4 (+0.0 to +17.3) |
| N1 − B1 (paired) | -4.2 (-13.1 to +4.2) |
| N1 − B2 (paired) | +4.9 (-3.5 to +13.2) |
| N1 on the eight LLM criteria (descriptive) | +11.2 (+0.0 to +22.2) |

**Reading (preregistered): drop N1.**

## Per criterion (share counted up / down)

| criterion | refactor up | refactor down | control up | control down |
|---|---|---|---|---|
| cohesion | 9.1% | 4.9% | 4.2% | 5.6% |
| analysability | 19.6% | 5.6% | 8.4% | 12.6% |
| naming | 5.6% | 3.5% | 4.2% | 4.2% |
| error_handling | 9.1% | 5.6% | 9.8% | 5.6% |
| types | 9.8% | 10.5% | 4.2% | 10.5% |
| testability | 11.2% | 8.4% | 4.9% | 4.2% |
| comments | 5.6% | 4.2% | 13.3% | 7.0% |
| dead_code | 19.6% | 7.0% | 15.4% | 11.9% |
| file_length | 4.9% | 0.0% | 0.0% | 8.4% |
| unchecked_casts | 2.1% | 0.7% | 2.8% | 1.4% |
