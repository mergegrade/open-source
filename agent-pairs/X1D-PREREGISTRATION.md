# X1d preregistration: real before/after pairs with sizes within ±30% (2026-12-09)

Committed before the X1d candidates are mined or scored. Changes after this commit get a dated
amendment at the end; nothing above it is edited.

## Why

X1c (`X1C-PREREGISTRATION.md`, `x1c-results.md`) looked for real commits that rewrote one file,
kept its size within ±10% and moved its MergeGrade score by 10 points or more. Of 132 candidates
none did (largest change 9.0). X1d widens only the size rule, to ±30%, and corrects for the size
difference in the outcome, so that both versions of every pair are still real developer code and
both sides still get the same task.

The question is X1c's: for the same task, does a coding agent change fewer source lines in the
better-scored real version of a file, without passing less often?

What we already know before mining: the 132 X1c candidates (all within ±10%) are a subset of
X1d's, and their scores are known (`x1c-scores.csv`); none reaches a 10-point gap. Those scores
are reused, not re-scored.

## Pairs

Everything as X1c (rules 1-2 and 4-9, repositories, dates, seed 20261209, scoring order, at most
3 pairs per repository, target 12 pairs from at least 4 repositories, stop below 8), except:

- **Rule 3 (size):** `F` has 120–450 lines before and after, and the line counts differ by at most
  **30%** of the before count.
- Candidates go to `x1d-candidates.csv` and scores to `x1d-scores.csv`. Candidates also in
  `x1c-candidates.csv` take their X1c scores unchanged.

## Tasks and runs

As X1c: 4 tasks per pair with a hidden test and one reference change per side, 5 repetitions per
side per task, 480 runs at 12 pairs, one at a time on the Mac mini, same agent, model and harness.
**The main runs need the owner's go-ahead after pair selection** (cost about US$90–100 at list
price, 15–18 hours).

## Primary measure and the size correction

The two versions of a pair may now differ in length by up to 30%, and a longer file can need a
longer change. So the primary measure is relative to the side's own reference change:

- **Primary: excess ratio** = source lines changed (X1c's definition: final diff, test files and
  the hidden test left out) ÷ lines in that side's reference change (`reference-clean.patch` or
  `reference-messy.patch`, test files left out).
- Model: `log(1 + sourceLines) − log(referenceLines) ~ clean + (1 | task)`, REML, 95% CI with t on
  (tasks − 1) df; the ratio clean/messy is `exp` of the side effect.
- Sensitivity (reported, not the verdict): X1c's unnormalised model with `log(lines clean / lines
  messy)` of the pair file added as a covariate; leave-one-pair-out; commit direction split;
  pairs within ±10% only.
- Reference changes on the two sides of a task must differ by at most 25% in lines; a task that
  cannot meet this is rewritten before calibration.

Verdict thresholds, pass-rate guard and the public-wording rule: exactly as X1c.

## Known limits, fixed now

All of X1c's, and: a size difference of up to 30% between sides, handled by the reference
normalisation and checked by the ±10% subset; whatever made a developer rewrite a file may also
make it easier or harder to change.
