# N1: count only criterion changes above the invariance noise (preregistration)

Written 2026-12-13 KST at the user's request (13:13Z: "1번을 사전등록 하고 DT 끝난 뒤에 설계하자"),
before any N1 measure is computed. Step 1 of three for "how the score sees a change"; steps 2
(canonicalise before scoring, average over neutral variants) and 3 (confirm on new data) are designed
after DT. N1 makes no request to any engine and costs nothing.

## Why

The engine is deterministic (`results-jitter.md`: 100 of 100 files identical on repeat), so averaging
repeat scorings changes nothing. What moves the score without a real change is content that does not
change meaning: in V1, reformatting (I1), reordering functions (I2) and sorting imports (I3) moved the
total by 0.60 points on average (`results-v1.md`), about the same as the mean change of a V2c refactor
(0.58). The total adds up criteria with different noise. N1 asks whether counting, per criterion,
only changes larger than that criterion's own invariance noise separates refactors from controls
better than the total does.

## Status: exploratory

N1 is computed on V2c, whose pairs have already been analysed (`results-v2c.md`) and whose
per-criterion rose differences were explored (`EXPLORATORY-v2c.md`, not committed, A4). So N1 cannot
confirm anything; it decides only whether the idea goes on to step 3 on data not yet seen (DT's new
pairs, V6).

## Data (fixed now)

- **Noise:** `scores.jsonl` (V1). For every scored invariance variant (kinds I1, I2, I3; 216 rows in
  the file, those with status scored) and each of the ten criteria c, |variant c − original c|, where
  the original is the same file's kind O, rep 0. Thresholds: t_c = the 95th percentile of those
  values (numpy default linear interpolation), and t_total the same for the total score.
- **Pairs:** `v2c-pairs.csv` and `v2c-scores.jsonl`, the 143 V2c pairs with both sides of both
  changes scored, as in `results-v2c.md` (split-outs included, as in its primary).

## Measures

For each change and criterion c, Δc = after c − before c, rounded to 0.1. A criterion counts as
**up** if Δc > t_c and **down** if Δc < −t_c.

- **N1 (primary of this step):** a change *improves* if (criteria up) − (criteria down) ≥ 1, over all
  ten criteria. Rose difference = share of refactors that improve − share of controls that improve.
- **Baselines on the same pairs:** (B1) total Δ > 0, as in V2c's primary; (B2) total Δ > t_total.
- **Comparison:** N1 − B1 and N1 − B2, paired, with a 95% bootstrap CI over refactor commits
  (2,000 resamples, seed 20261226), resampling whole pairs as in `v2c-analyze.mjs`.
- **Descriptive:** each t_c; per criterion the share of refactors and of controls counted up and down
  (a control counted as changed is a false alarm); the same N1 rule restricted to the eight LLM
  criteria.

## Reading (fixed now)

- **Go to step 3 with N1:** the CI of N1 − B1 lies above 0. Step 3 then tests N1 on DT's new pairs
  and V6 under its own preregistration.
- **Drop N1:** the CI of N1 − B1 lies below 0, or N1's point estimate is not above B1's.
- **Otherwise:** unclear; reported as such, and the choice of whether step 3 includes N1 is the
  user's.
- Whatever N1 shows, step 2 (canonicalisation, neutral-variant averaging) is designed after DT as
  planned; N1 does not decide it.

## Code and output

`n1_analyze.py` → `results-n1.md`, `results-n1.json`, written and committed before it is run.
Run after DT's analysis is committed, so that DT is not affected.
