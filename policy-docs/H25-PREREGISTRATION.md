# H25 cheap check: are cleanups, read on their own, better code? (preregistration)

2026-12-15. Written before any reading of this kind. The owner approved it on 2026-12-15 11:00 KST
("start steps 1 and 2"). It uses only changes that already exist; no agent runs.

## Why

R6 found that a fix-prompt turn added to a small task loses a blind comparison of whole changes
(F against R: 3 of 22 decided pairs), and the labellers' reasons were about scope: the refactor was
off task. That reading could not say whether the refactored code itself is easier to maintain.
H25 says it is: **the product's fix prompt, used as a cleanup of its own and not mixed into a task
change, leaves a file that blind readers pick over the file it started from.**

If this fails, the "separate cleanup pull requests" arm is left out of the later sequence experiment.

## Material (all of it exists)

| part | what | where (Mac) | items |
|---|---|---|---|
| file | W4's runs: one target file, improved once by the fix prompt (P) or by a generic instruction (G) | `~/h15-data/runs/<order>-<file_id>-<prompt>/before`, `/after` | 120 (60 files × 2) |
| change | R6's second turns: the files a task changed, improved once after the task (arms F, RF, S) | `~/r5-data/r6-runs/<task>-<arm>/turn.patch` | 90 |

`h25-items.csv` (committed with this file) holds the 210 items in the seeded reading order
(`h25_measure.py draw`, seed 20261219). It is drawn from `h15-runs.csv` and `r6-runs.csv` only.

## Reading

Two labellers, as in R5 and R6: Claude Code headless (`claude-sonnet-5-5`, tools off, empty
directory) and Aside (`aside exec --agent claude-code`). A reply that does not parse is asked once
more. Prompts are fixed: `h25-file-prompt.md`, `h25-change-prompt.md`.

- **Part "file".** The labeller sees two versions, A and B, of the target file, each with the files
  that version's run created (the target first, each under a line with its path), at most 40,000
  characters a version. It is not told which came first. It answers A, B or same to "which version
  leaves the code easier to maintain". Which of before and after is shown as A is drawn per item;
  Aside sees them the other way round.
- **Part "change".** The labeller sees one diff, at most 60,000 characters, described as a pull
  request of its own that is not meant to change behaviour, and answers whether the code after it is
  better, worse or the same to maintain. The diff is the turn's `turn.patch` either as it is or
  rewritten as the opposite change (`reverse_diff`: roles of removed and added lines swapped, removed
  lines kept first, file headers and hunk ranges swapped, blob ids dropped in both directions). The
  direction is drawn per item; Aside sees the other direction. "Better" for a reversed diff counts
  for the code before the turn.
- An item's answer is `after`, `before` or `same`. Outcome of an item: `after` or `before` when both
  labellers give it, `same` when both say same, otherwise `split`.
- `clipped` records that a shown text passed the length cap.

## Verdict

Groups: **W4-P** (the verdict), W4-G, R6-F, R6-RF, R6-S (secondary, same rule, no decision hangs on
them). For a group, in this order (`h25_analyze.py`):

1. Fewer items read by both labellers than the minimum (W4 groups 40 of 60, R6 groups 20 of 30):
   **none**.
2. Both say same on half or more of the items read: **no practical difference**.
3. Fewer decided items than the minimum (W4 groups 25, R6 groups 15): **none**.
4. `after` in 60% or more of the decided items, the lower end of the 95% interval above 50%
   (percentile bootstrap over items, 2,000 draws, seed 20261219), and above 50% with any one
   repository left out: **after better**.
5. The mirror image (40% or less, upper end below 50%, below 50% with any one repository left out):
   **before better**.
6. Otherwise **not shown**.

H25 passes the cheap check only on **after better** in W4-P. Any other verdict there: the separate
cleanup arm is not added to the sequence experiment on this evidence (the owner may still decide
otherwise).

## Secondary, descriptive (no verdict)

- Each group again without clipped items, and with valid changes only (W4: tests, type check and
  exports; R6: tests and type check).
- W4: share picking `after` under P minus under G, bootstrap over files; outcomes by start-score band.
- Score link: the grader's score change where `after` is picked and where `before` is picked, and
  the share picking `after` among items whose score rose by 1.7 or more against the rest. This asks
  whether a rise of the score goes with what blind readers pick.
- Each labeller's picks, the share of same answers and kappa, per group.
- Calls, failures, minutes and Claude Code's list price (`h25-label-calls.csv`).

## What is kept where

Committed: this file, the two prompts, `h25_measure.py`, `h25_analyze.py`, `test_h25.py`,
`h25-items.csv`; after the reading `h25-read-claude.csv`, `h25-read-aside.csv` (item, answer, raw
answer, one-sentence reason of at most 160 characters, clipped, status), `h25-label-calls.csv`, and
the results. Not committed: file texts, diffs, prompts with code, raw replies.

## Limits known now

- Both labellers are models, the same two as in R6.
- W4's files come from four repositories, two of them ours; R6's from six.
- A reversed refactor may still be recognisable as one; the opposite-direction design makes a
  shared lean show up as disagreement, not as a verdict.
- The R6 turns were made right after a task on the files the task changed, and their diffs can be
  long: the largest are cut at the cap.
- "Picked by blind readers" is not the cost of the next change; that is measured later (H26).

## Cost

About 420 calls. By R6's rate about 35 minutes and about US$10 to 15 at list price for Claude Code.
The Mac runs `python3 h25_measure.py read ~/h15-data ~/r5-data` and pushes the three CSV files; the
cloud runs `h25_analyze.py` and reports.
