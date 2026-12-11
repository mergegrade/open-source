# Score jitter: how much does the same file's score move between scorings? (preregistration)

Written 2026-12-11 KST, approved by the user on 2026-12-11 (21:32 KST), before any repeat scoring.

## Why

The gates compare scores to a fraction of a point (`GATE_TOLERANCE` 0.5) and to a fixed bar (85),
and V6b found that runs of the same task differ by only a few points. If the same file's score moves
between scorings by more than that, gate decisions and small differences are partly chance.

## Files (fixed now, chosen without reading any score)

100 after files from V6 whose after version was scored, drawn with `random.Random(20261217)`, 25 from
each length band of the after file: under 200 lines, 200-399, 400-699, 700 or more. Within a band,
languages are drawn in proportion to the band (stratified by language: the draw is made per language
with largest-remainder rounding). The draw is written to `jitter-files.csv` and committed before
scoring.

## Scoring

Each file is scored three more times with the production engine, `noCache: true`, one request at a
time, in the same way as V6 (`v6-score.mjs`, same path and languageName): 300 requests, about
US$0.50. Output: `jitter-scores.jsonl`. The stored V6 score is a fourth repeat (same engine and
rubric; reported separately in case the engine changed since).

## Measures

- Per file: standard deviation and range (max − min) of the three new scores; mean over files with a
  bootstrap 95% CI (over files, 2,000 resamples, seed 20261217), by length band and per criterion.
- **Repeatability limit**: 2.77 × the pooled within-file SD (the difference two scorings of one file
  stay within 95% of the time).
- **Gate flips**: the share of pairs of repeat scorings of one file that differ by more than 0.5
  points (a decision at `GATE_TOLERANCE` could change), and the share of files whose repeats fall on
  both sides of 85.
- **Signal to noise**: the repeatability limit against the median within-task |score difference|
  between resolved and unresolved runs in V6.

## Uses (fixed now)

- If the repeatability limit is above 0.5 points, the gate tolerance is below the engine's noise and
  should be raised to at least the limit (or the gate should compare averages of repeated scorings).
- If more than 10% of files straddle 85, a fixed 85 bar is partly a coin toss near the bar.
- Both feed the gate-experiment write-up and the next engine changes. Every result is reported.

Code: `jitter_pick.py` (draw), `jitter-score.mjs` (scoring), `jitter_analyze.py` → `results-jitter.md`.
