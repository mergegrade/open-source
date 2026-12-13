# V2c follow-up results (exploratory; V2C-FOLLOWUP.md)

Pairs: 143. V2c's verdict does not change.

## A. Refactors whose score did not rise

- A1: of 143 refactors, rose 86, unchanged 4, fell 53.

A2, by changed share (cut points from refactors: 15%, 24%):

| third | refactors | refactor rose | refactor mean Δ | controls | control rose | control mean Δ |
|---|---|---|---|---|---|---|
| low | 47 | 63.8% | +0.97 | 51 | 37.3% | -0.48 |
| middle | 48 | 54.2% | +0.36 | 48 | 47.9% | +0.08 |
| high | 48 | 62.5% | +0.42 | 44 | 43.2% | +0.55 |

A2, by lines before (cut points from refactors: 95, 242):

| third | refactors | refactor rose | refactor mean Δ | controls | control rose | control mean Δ |
|---|---|---|---|---|---|---|
| low | 47 | 55.3% | +0.14 | 40 | 47.5% | +0.08 |
| middle | 47 | 53.2% | +0.43 | 55 | 40.0% | -0.04 |
| high | 49 | 71.4% | +1.13 | 48 | 41.7% | +0.05 |

A3, mean change per criterion:

| criterion | refactors that rose | refactors that did not |
|---|---|---|
| cohesion | +0.060 | -0.032 |
| analysability | +0.103 | -0.044 |
| naming | +0.047 | -0.030 |
| error_handling | +0.053 | -0.060 |
| types | +0.049 | -0.093 |
| testability | +0.088 | -0.084 |
| comments | +0.042 | -0.025 |
| dead_code | +0.149 | -0.072 |
| file_length | +0.052 | -0.007 |

## B. Criteria one by one

Rose / fell = share of file changes whose value went up / down. Net = rose − fell. Differences are refactor − control; 95% CI by bootstrap over refactor commits (2,000, seed 20261224).

| measure | refactor rose / fell | control rose / fell | net difference (95% CI) | rose difference (95% CI) | mean Δ difference (95% CI) |
|---|---|---|---|---|---|
| cohesion | 35.0% / 17.5% | 19.6% / 27.3% | +25.2 (+8.7 to +41.4) | +15.4 (+4.3 to +26.6) | +0.032 (+0.007 to +0.058) |
| analysability | 44.1% / 23.8% | 23.8% / 37.1% | +33.6 (+16.4 to +50.7) | +20.3 (+10.1 to +30.5) | +0.056 (+0.019 to +0.091) |
| naming | 27.3% / 17.5% | 24.5% / 20.3% | +5.6 (-9.9 to +21.0) | +2.8 (-6.6 to +12.7) | +0.015 (-0.010 to +0.041) |
| error_handling | 25.9% / 29.4% | 28.7% / 22.4% | -9.8 (-26.4 to +7.6) | -2.8 (-13.3 to +7.7) | -0.017 (-0.058 to +0.027) |
| types | 23.8% / 25.9% | 22.4% / 23.8% | -0.7 (-15.3 to +14.0) | +1.4 (-7.4 to +9.8) | +0.002 (-0.053 to +0.060) |
| testability | 33.6% / 28.0% | 25.2% / 25.9% | +6.3 (-10.5 to +23.9) | +8.4 (-1.5 to +18.5) | +0.017 (-0.020 to +0.055) |
| comments | 32.9% / 19.6% | 31.5% / 21.0% | +2.8 (-12.1 to +18.9) | +1.4 (-9.0 to +12.3) | -0.013 (-0.048 to +0.024) |
| dead_code | 33.6% / 28.7% | 32.2% / 21.0% | -6.3 (-25.2 to +13.0) | +1.4 (-10.0 to +13.4) | +0.017 (-0.050 to +0.086) |
| file_length | 7.0% / 2.8% | 1.4% / 13.3% | +16.1 (+7.4 to +25.2) | +5.6 (+1.4 to +10.8) | +0.094 (+0.048 to +0.142) |
| llm | 56.6% / 35.7% | 44.8% / 47.6% | +23.8 (-1.3 to +47.1) | +11.9 (-0.7 to +23.9) | +0.014 (-0.009 to +0.037) |
| score | 60.1% / 37.1% | 42.7% / 53.8% | +34.3 (+10.1 to +56.8) | +17.5 (+4.9 to +29.0) | +0.557 (+0.063 to +1.047) |

## Added after the plan: by starting score

Not in V2C-FOLLOWUP.md; added because the first reading of A suggested it. Refactors cut into
thirds by score before (cut points 65.6, 75.3); controls in the same bins by their own score.

| third | refactors | refactor rose | refactor mean Δ | controls | control rose | control mean Δ |
|---|---|---|---|---|---|---|
| low (< 65.6) | 47 | 76.6% | +1.69 | 61 | 49.2% | +0.46 |
| middle | 48 | 64.6% | +0.41 | 48 | 41.7% | -0.26 |
| high (≥ 75.3) | 48 | 39.6% | -0.35 | 34 | 32.4% | -0.38 |

Of the 57 refactors that did not rise, 40 fell by less than 1 point (median −0.7). Median score
before: 67.7 for refactors that rose, 75.3 for those that did not. Controls show the same slope, so
part of it is regression to the mean; the refactor − control gap is still largest in the low third.

## A4, reading the diffs (`v2c-a4-reasons.csv`, d4ab89e; Claude Opus 5.5, $2.53)

| reason | did not rise (57) | rose (86) |
|---|---|---|
| 1 too small for the file | 3 (5%) | 10 (12%) |
| 2 outside the rubric | 30 (53%) | 42 (49%) |
| 3 missed | 13 (23%) | 24 (28%) |
| 4 made it worse | 6 (11%) | 1 (1%) |
| 5 not a refactor | 5 (9%) | 9 (10%) |

The reader saw each criterion's before and after (not the total), so "missed" partly follows the
criteria that fell. The mix of reasons is close in both groups, so the reasons do not separate the
two well; "made it worse" is the one clear difference.

## Reading (exploratory)

- Dilution is not the main reason. Refactors with a small changed share rose as often as others
  (63.8% low third), the reader called only 5% "too small", and the gap to controls is largest in
  the largest files (71.4% vs 41.7%).
- Starting score matters: refactors of files below 65.6 rose 76.6% (controls 49.2%), files at 75.3
  or above 39.6% (controls 32.4%). Part of this is regression to the mean.
- The signal sits in analysability (net +33.6, CI +16.4 to +50.7) and cohesion (+25.2, +8.7 to
  +41.4), plus file length. The other six AI criteria show no difference; neither of the two is
  clearly larger than the score itself.
- About half of the improvements happen outside the scored file (moves to shared modules,
  cross-file renames, API swaps), which a per-file score cannot see. About a quarter of the
  non-rising ones read as misses, mostly in dead_code and types (deleting unused code lowered
  dead_code; string constants to an enum lowered types). Those are leads for the judge's anchors,
  to be checked on new data before any change.
