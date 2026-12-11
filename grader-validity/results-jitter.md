# Score jitter results: the engine is deterministic

As preregistered in `JITTER-PREREGISTRATION.md` (commit f17eb76, before any repeat scoring).
100 after files from V6 (25 per length band, drawn by `jitter_pick.py`, `jitter-files.csv`), each
scored three more times with the production engine, `noCache: true`, on 2026-12-12 00:51–00:57 KST.
All 300 requests were scored. Code: `jitter-score.mjs`, `jitter_analyze.py` → `results-jitter.json`.

## Results

| measure | value |
|---|---|
| files with three identical scores | **100 of 100** |
| within-file SD, total score (mean over files) | 0.00 (95% CI 0.00–0.00) |
| repeatability limit (2.77 × pooled SD) | **0.00 points** |
| pairs of repeats differing by > 0.5 points | 0% |
| files whose repeats straddle 85 | 0% |
| per-criterion SD (1-5 scale) | 0.00 for all ten |
| repeats vs the stored V6 score (mean absolute difference) | 0.00 |

Identical in every length band. The repeats were real model calls, not cache hits: every request
reports input tokens (median 5,326) and took a median 0.9 s.

## Uses (preregistered)

- The repeatability limit (0) is below the gate tolerance (0.5): the tolerance does not need to be
  raised for repeat noise, and averaging repeated scorings would change nothing.
- No file straddles 85: the 85 bar is not a coin toss at the repeat level.
- Signal to noise: within-task score differences of a few points (V6, V6b) are not scoring noise;
  they are differences the engine reproduces exactly.

## What this does not show

Determinism is not robustness. The same bytes get the same score, but this study does not test
how much the score moves under edits that should not matter (renaming a local variable,
reformatting, reordering functions). In the gate experiment the agent raised scores by about
2 points with large refactors, and V6c found the judged criteria follow file length. Measuring
the score's sensitivity to small, quality-neutral edits is the natural next check. It was not part
of this preregistration.
