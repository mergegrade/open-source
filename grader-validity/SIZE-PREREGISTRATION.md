# SIZE: does taking file length out of the score make it a better judge? (preregistration)

Written 2026-12-13 KST, committed with its code before any length curve has been fitted and before any
adjusted score exists. The user asked for it on 2026-12-13 10:13 KST ("크기 보정 부터 먼저 시험해보자").
No new scoring: only scores already committed are used. Cost US$0.

**Known when writing:** every earlier result, including these on the same data:
- V3: lines alone correlate −0.72 with the experts' rating. So part of the length effect may be real.
- V4: OR 0.596 per 10 points with size terms, 0.678 without; within-PR concordance 0.598.
- V6: concordance 0.612; size-matched 0.581; within-task ρ with log(lines) −0.24; fewer lines alone 0.549.
- E1: a mechanical split gains +1.49 points, line-weighted. T2: cleanup minus split +0.08.

So this is a test on data seen before, with an adjustment that is fixed without using any label. It is
not a fresh-sample confirmation.

## What an adjustment can and cannot do

The adjustment below is a straight line in log(lines). The V4 and V6 primary models already hold
log(lines) as a covariate, so their odds ratio hardly changes, by construction. It **cannot** turn V6's
"inconclusive beyond size" into a pass. What it can change is the score a user sees: its ranking of files
of different length, and what a split earns. Those are what is tested.

## Adjustment (fixed now)

`adjusted = score − b × (ln(L) − ln(200))`, L = the engine's `lines` (non-blank) held to 10–2,000.
The result is not clipped to 0–100. b is the least-squares slope of score on ln(L), with one intercept
per language, from reference files whose labels are never read:

| route | applied to | reference files |
|---|---|---|
| product | TS/JS and Python | V4's scored files in pull requests outside V4's informative set, minus E1's 60 originals |
| research | all other languages | GoodCodeBench **before** files (V6e's unique before files; no patch, so no verdict) |

**Secondary form (percentile):** the share of the 100 reference files of the same route nearest in ln(L)
that score lower (ties ½), × 100. It allows a curved length effect.

## Tests (2,000 bootstrap resamples, seed 20261215, 95% percentile intervals)

| id | data | measure: adjusted minus raw |
|---|---|---|
| G | V6: 91 informative tasks, score of the reviewed after file | within-task concordance, resampling tasks |
| R | V4: 154 informative pull requests, final labels | within-PR concordance, resampling pull requests |
| X | V3: 304 Java files, expert ratings | concordance over all pairs of files with different ratings, resampling files |
| S | E1: 47 split files | line-weighted change from the split under the adjusted score, resampling files |
| L | V6's scored after files | within-task Spearman ρ with ln(L) (V6c's method) |

Descriptive: the same for the percentile form; V6's size-matched concordance; T2's cleanup minus split.
Only aggregates of V3's labels are printed. Before anything is read, the raw scores must reproduce
V6's 0.612, V4's 0.598 and E1's +1.49 (±0.005, ±0.005, ±0.02); otherwise stop.

## Readings (linear form only)

- **Removes length:** |ρ| < 0.10 in L, and S has its 90% interval inside ±1 (E1's neutral band).
- For each of G, R, X: **better** = CI lower bound > 0; **worse** = CI upper bound < 0; **not worse** =
  CI lower bound > −0.03; otherwise unclear.
- **Propose it for the product** only if it removes length and is not worse on G, R and X.
- If it is worse on any of them, length carries real information there, and the score is left as it is.
- Anything else: inconclusive, score left as it is.

## Limits

Old data, seen before. Languages other than TS/JS and Python have only the GoodCodeBench reference.
A between-file slope need not equal what shortening one file does to its score. The split is already
handled in the product by group scoring (M), so S alone is no reason to adopt this.

Code: `size_adjust.py` → `results-size.json`; tests `test_size_adjust.py`.
