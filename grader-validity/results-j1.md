# J1 results: Java wording vs the V3 request, same 304 expert-rated files

Files compared: 304 of 304 (scored by both).

## Primary

- Ordinal logistic, expert ~ log(lines) + J1 score: coefficient 0.160 per point, LR p = 1.5e-14.
- Same-size concordance, J1: 0.775 (95% CI 0.712 to 0.830); baseline (V3 request): 0.797.
- Paired difference J1 − baseline: -0.023 (95% CI -0.047 to -0.001, bootstrap over files, 1000).
- **Verdict: pass** (pass: p < .01 with a positive coefficient, concordance ≥ 0.65, CI lower bound > -0.05).

## Secondary (no verdict)

- Difference CI above 0: no (not a claim of improvement).
- Mean of the 8 LLM criteria: difference -0.028 (95% CI -0.053 to -0.005).
- Files with a Java cast match (unchecked_casts < 5): 11.

| criterion | mean J1 | mean baseline | Spearman J1–expert | Spearman baseline–expert |
|---|---|---|---|---|
| types | 3.32 | 3.69 | 0.445 | 0.406 |
| error_handling | 3.98 | 3.60 | 0.574 | 0.640 |
| testability | 2.75 | 3.10 | 0.447 | 0.573 |

| project | files | Spearman J1–expert | Spearman baseline–expert |
|---|---|---|---|
| aoi | 73 | 0.733 | 0.771 |
| argoUML | 74 | 0.834 | 0.829 |
| diarymanagement | 11 | 0.265 | 0.300 |
| jsweet | 73 | 0.528 | 0.528 |
| junit4 | 73 | 0.479 | 0.464 |
