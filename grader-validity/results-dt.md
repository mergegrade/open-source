# DT results: revised dead_code and types anchors on new refactor pairs

Preregistration: `DT-PREREGISTRATION.md` (approved e577352). Current rubric: mergegrade-app main 81171d0; revised: branch e713e50 (rubric 2026-12-13-dt). Both run locally with `wrangler dev`; production was not called. Cost US$3.70 (cap $8).

New pairs with both sides scored under both rubrics: 177 (refactor commits 147).

## Primary (rose difference = refactor share up − control share up, per criterion)

| criterion | current | revised | revised − current (CI) | reading |
|---|---|---|---|---|
| dead_code | +7.3 | +2.8 | -4.5 (-14.8 to +5.9, 97.5%) | **no gain** |
| types | +5.1 | +7.9 | +2.8 (-8.0 to +13.0, 97.5%) | **no gain** |

Points are percentage points. better: the CI's lower bound above 0.

## Guards

| guard | current | revised | revised − current (95% CI) | bar | holds |
|---|---|---|---|---|---|
| G1 total score, rose difference (new pairs) | +11.9 | +16.9 | +5.1 (-3.0 to +12.9) | lower > −3.0 | no |
| G2 V3 same-size concordance (304 Java files) | 0.764 | 0.749 | -0.015 (-0.056 to +0.022) | lower > −0.02 | no |
| G3 V4 within-PR concordance (745 files, 154 PRs) | 0.598 | 0.605 | +0.008 (-0.002 to +0.019) | lower > −0.03 | yes |
| G4 V1 neutral edits within 2 points (revised) | | 212/216 (98.1%) | | ≥ 95% | yes |

**Guards: not all hold.** G2 and G3 compare the revised scores with the stored V3 and V4 scores; the current engine reproduced stored scores within 0.1 on check 30/30, v1 20/20, v3 3/20, v4 20/20 checked files.

## Descriptive

Other criteria on the new pairs (mean change and rose difference, current → revised):

| criterion | mean change, current | mean change, revised | rose difference, current | rose difference, revised |
|---|---|---|---|---|
| cohesion | 0.022 | 0.023 | +13.6 | +13.0 |
| analysability | 0.018 | 0.018 | +11.3 | +16.4 |
| naming | 0.018 | 0.019 | +4.0 | +2.8 |
| error_handling | 0.027 | 0.026 | -10.7 | -7.9 |
| testability | 0.009 | 0.011 | +5.6 | +1.7 |
| comments | 0.030 | 0.028 | -12.4 | -5.1 |

Revised rubric on V2c's 143 pairs (where the leads came from; not a test): dead_code +1.4 → +0.0; types +1.4 → +0.0; total +17.5 → +16.8.

## Addendum A: criterion-level change (current rubric, new pairs)

Preregistered in DT-PREREGISTRATION.md Addendum A (791a072). Bootstrap over refactor commits (2,000, seed 20261226), 95%. Score rose difference on the same pairs: +11.9.

| criterion | rose difference (CI) | A1 confirmed | minus score rose difference (CI) | A2 larger than the score |
|---|---|---|---|---|
| analysability | +11.3 (+2.3 to +19.7) | **yes** | -0.6 (-11.9 to +9.6) | **no** |
| cohesion | +13.6 (+4.1 to +23.0) | **yes** | +1.7 (-9.3 to +11.7) | **no** |

Secondary (refactor − control, percentage points):

| criterion | rose difference (CI) | fell difference (CI) | net difference (CI) |
|---|---|---|---|
| cohesion | +13.6 (+4.1 to +23.0) | -7.9 (-15.6 to +0.0) | +21.5 (+7.6 to +35.4) |
| analysability | +11.3 (+2.3 to +19.7) | -18.1 (-26.8 to -9.1) | +29.4 (+13.6 to +44.4) |
| naming | +4.0 (-5.7 to +13.1) | -0.6 (-8.4 to +7.3) | +4.5 (-9.6 to +18.3) |
| error_handling | -10.7 (-19.7 to -1.7) | +3.4 (-4.7 to +11.4) | -14.1 (-28.3 to +0.6) |
| types | +5.1 (-5.2 to +15.6) | +2.3 (-7.3 to +11.1) | +2.8 (-13.3 to +20.3) |
| testability | +5.6 (-4.1 to +16.3) | +5.6 (-3.2 to +14.0) | +0.0 (-15.2 to +15.9) |
| comments | -12.4 (-21.8 to -2.8) | +2.8 (-5.9 to +11.5) | -15.3 (-30.3 to -0.6) |
| dead_code | +7.3 (-1.8 to +17.0) | -7.9 (-17.8 to +1.2) | +15.3 (-0.6 to +32.2) |
| file_length | +2.3 (+0.0 to +4.9) | -5.1 (-9.7 to -0.6) | +7.3 (+2.2 to +12.8) |

Both confirmed → a mock-up of the PR comment with per-criterion changes beside the score, for the user to review before any code.

## What follows (as preregistered)

- No criterion is better → the current anchors stay; the result is recorded.
## Notes on the run (added by hand after the analysis; no extra scoring)

- **G2 compares two engines.** The current engine (81171d0) reproduced only 3 of 20 stored V3 scores
  within 0.1 (differences −4.3 to +1.8, mostly negative). V3 was scored on 2026-12-09 with an earlier
  production engine; the Java path has changed since. So G2's "revised − current" mixes the anchor
  change with that drift, and its failure (lower bound −0.056 against −0.02) is not evidence about the
  revised anchors alone. Rescoring the 304 V3 files with the current engine (about US$0.6) would fix
  the comparison; that is not in the preregistration and was not done. The verdict does not depend on
  it: neither criterion is better, so the current anchors stay whatever G2 shows.
- **G1** misses its bar by rounding: lower bound −3.0 against "> −3.0". The total score's rose
  difference was higher with the revised rubric (+16.9 against +11.9).
- Labels: Aside, 640 items in 16 files, no tool or search use; audit 35/40 (87.5%). Batch 16 was re-run
  alone after the first run was cut off with the previous process.
- Scored 3,363 requests, all scored, US$3.70.
- **G2 rechecked (added 2026-12-14, `results-v3-recheck.md`):** against the current engine rescored on the same 304 V3 files, revised − current concordance is +0.000 (95% CI −0.019 to +0.021), which holds the bar; the stored-score gap came from the Java wording added on 2026-12-11 (D-126). DT's verdict is unchanged.
