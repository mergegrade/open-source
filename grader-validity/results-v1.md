# V1 results: reliability

Requests: 995 (not scored: 0). Production engine, noCache, one at a time.

## Retest (5 scorings of each original)

- Files: 100; ICC(1,1) 1.000; per-file range median 0.0, max 0.0; mean within-file SD 0.00.
- **Pass** (ICC ≥ 0.90 and median range ≤ 2).

## Invariance (I1 reformat, I2 reorder functions, I3 sort imports)

| kind | n | mean abs Δ | abs Δ ≤ 2 |
|---|---|---|---|
| I1 | 100 | 0.65 | 97 |
| I2 | 42 | 0.76 | 41 |
| I3 | 74 | 0.44 | 73 |

- 211 of 216 (97.7%) within 2 points. **Pass** (≥ 95%).
- Secondary: mean abs Δ 0.60 vs retest deviation 0.00.

## Sensitivity (rule-based degradations)

| rule | target criterion | n | mean Δ | 95% CI | share Δ < 0 | largest criterion drop | target drop | verdict |
|---|---|---|---|---|---|---|---|---|
| D1 | naming | 90 | -6.77 | -7.47 to -6.07 | 100% | naming | -1.88 | pass |
| D2 | analysability | 2 | -0.00 |  |  |  |  | insufficient |
| D3 | comments | 83 | -2.00 | -2.51 to -1.50 | 83% | comments | -0.34 | pass |
| D4 | error_handling | 20 | -7.13 | -8.27 to -5.98 | 100% | error_handling | -2.07 | pass |
| D5 | dead_code | 23 | -3.31 | -4.20 to -2.42 | 96% | dead_code | -1.65 | pass |
| D6 | types | 61 | -6.85 | -8.55 to -5.16 | 87% | types | -1.27 | pass |

- 5 of 5 decided rules pass.

**V1 verdict: reliable** (retest, invariance and ≥ 5 of the 6 rules, insufficient rules left out of the count).
## Reading (written after the analysis, not preregistered)

- The engine is deterministic for a given text: five scorings of each of the 100 files gave the
  same total and the same criterion scores every time. Any movement under invariant edits is
  therefore the judge reading a different text, not sampling noise.
- Invariant edits moved the score by 0.6 points on average; the largest moves were −4.3
  (f070, reformat), −3.2 (f050, function order) and −2.5 (f090, reformat).
- In every decided degradation rule the criterion it targets dropped the most of the eight,
  so the criterion breakdown points at the right problem, not only the total.
- D3 (comments removed) is the weakest: 83% of files dropped (threshold 80%), mean −2.0.
- D2 (inlined numeric constants) applied to only 2 files: the sample rarely has top-level
  numeric constants; untested.
- 21 of 277 degraded variants scored higher than their original.
