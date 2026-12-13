# V2c follow-up: refactors whose score did not rise, and criteria one by one (exploratory)

Written 2026-12-13 14:35 KST, after V2c's results (`results-v2c.md`, 3bb8d94) and before any of the
analyses below were run. The user asked for both. They are **exploratory**: V2c's verdict
(inconclusive, direction confirmed) does not change, and nothing here is a test. V2c's mean change
per criterion was already printed in `results-v2c.md`, so part B is not blind.

Data: `v2c-pairs.csv` and `v2c-scores.jsonl` (143 pairs, 286 file changes, all scored). No new
score is requested. Script: `v2c_followup.py` → `results-v2c-followup.md`.

## A. Refactors whose score did not rise

V2c: 57 of 143 refactor file changes did not rise (Δ ≤ 0).

**A1, counts.** How many fell (Δ < 0) and how many stayed exactly the same (Δ = 0).

**A2, dilution.** Changed share = (added + deleted) / lines before. Refactors are cut into thirds by
changed share (cut points from the refactors); controls are put in the same bins by their own
share. The share that rose is given per third for both groups. The same by file size (lines
before, thirds). Reading: if refactors rise much more often in the top third of changed share, a
small change inside a large file is the main reason the score barely moves.

**A3, which criteria moved.** Mean change of each criterion among refactors that did not rise, and
among those that rose.

**A4, reading the diffs (on the user's Mac, where the diffs are).** Every refactor that did not
rise is read by `claude -p` (Claude Opus 5.5) with its diff (`-U2`, cut at 300 lines), subject, file
size and each criterion's before and after. It picks one reason:

1. too small for the file: a real improvement, but a small part of a long file;
2. outside the rubric: the change is real but none of the criteria is about it (for example
   renames across files, moving code between files, dependency or API swaps);
3. missed: a clear improvement that a criterion should have rewarded;
4. made it worse: the change adds indirection, length or noise in this file;
5. not a refactor: the label looks wrong.

The 86 refactors that rose get the same reading as a reference, so reasons can be compared between
the two groups. Only counts and one-line reasons in our own words are committed, no code.

## B. Criteria one by one

For each of the 8 AI criteria, file length, the AI mean (`llm`) and the score: the share of
refactors and controls whose value rose, the share that fell, and the net (rose − fell), with the
difference between groups and a 95% CI by bootstrap over refactor commits (2,000 resamples, seed
20261224, as V2). Mean change difference with the same CI.

Reading: a criterion has a larger signal than the score if its difference in net share is larger
than the score's and its CI excludes 0. With 11 comparisons, one CI that excludes 0 by chance is
expected now and then, so a single criterion is a lead for a preregistered check, not a finding.

## What would follow

- Dilution explains most non-rising refactors → the limit is "one score per whole file". The next
  step is a preregistered test of scoring the changed part together with the file (V6d's wording
  failed on GoodCodeBench, so any new version needs its own check).
- Many "missed" → the rubric or the judge's anchors are the next place to look.
- One or two criteria carry most of the signal → a preregistered check on new data before any
  weight or display changes.
