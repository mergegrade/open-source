# T4: the cost of the next change, from history (preregistration)

Written 2026-12-18 KST, before any later history of the sampled files was collected or read.
Approved by the owner on 2026-12-18 09:59 KST ("0단계와 실험 1부터"). Plan document:
"다음 실험 계획: 다음 변경 비용, 부채 생존 추적, 바뀐 줄의 새 이슈" (experiment 1).

Nothing here runs an agent or calls the grader. The scores were produced by V2b, V2c and DT and are
used as they stand. The outcome is the later Git history of each file, which nobody has looked at.

## Questions

- **A (premise).** After a real cleanup commit, do later changes to that file get smaller, compared
  with a control file of the same repository?
- **B (primary for goal "raising the score improves a real outcome").** Among cleaned files, does a
  larger score gain go with a larger drop in the size of later changes, and does that hold once the
  change in file length is controlled?

## Sample

Every pair of `grader-validity/v2b-pairs.csv` (61), `v2c-pairs.csv` (143) and `dt-pairs.csv` (177):
381 pairs, 79 repositories. A pair is one file changed by a commit labelled a behaviour-preserving
cleanup (`group=refactor`; labels passed a blind re-check at 87.5 to 90%) and one file changed by a
feature or fix commit of the same repository (`group=control`). The commit of a row is its **event**.

`t4_events.py` writes `t4-events.csv` from those files and from the stored scores
(`v2b-scores.jsonl`, `v2c-scores.jsonl`, `dt-scores.jsonl` set `pairs`, rubric `current`). It is
committed with this document. No pair is added or removed after the history is read, except by the
expansion rule below.

## History

- One clone per repository, default branch, `--shallow-since=2023-12-25`, taken on the run day.
- A **change** is a commit on the first-parent history of the default branch, compared with its
  first parent. A merged pull request is therefore one change whether it was squashed or merged.
  (The plan said "merge commits excluded". On a first-parent history that would drop every pull
  request of repositories that merge with merge commits, so merges are kept and read as one change.)
- **Lineage.** The file is followed through renames (`git -M`), forward and backward from the event.
- **Family.** A source file added by the event commit joins the file's family when at least 10 of
  its lines, and at least half of them, are lines the event commit deleted from the file. Lines are
  compared trimmed and count only when 8 characters or longer. At most 15 added files are examined.
  After the event a change touches the family when it touches the file or a member. Before the
  event the family is the file alone. (The plan named the analyzer's move detection. This plain
  line rule is used instead so that the whole measure runs from Git alone; it is stated here before
  any data.)
- **Left out of the windows:** the event itself, changes that touch more than 50 files, changes by a
  bot (author name or address matching `[bot]`, dependabot, renovate, github-actions,
  semantic-release, greenkeeper), and changes whose lines in the family sum to 0.
- **Windows.** Before: the 10 nearest remaining changes before the event that touch the file, no
  older than 365 days before the event. After: the 10 nearest after it that touch the family, no
  later than 365 days after the event.
- A file is **usable** with at least 3 changes in each window. A pair is usable when both of its
  files are, and both events were found on the first-parent history.

## Measures

- **Primary.** `size` of a window = the median, over its changes, of lines added plus lines deleted
  in the family. `r = size(after) / size(before)` for a file. For a pair
  `d = ln r(refactor) - ln r(control)`.
- **Secondary, reported only.** (1) Rework: the share of window changes followed within 14 days by a
  later change to the family whose subject matches
  `\b(fix(es|ed)?|bug(s|fix)?|hotfix|revert(s|ed)?|regression)\b` (for a change before the event,
  only followers before the event count). (2) Reverts: window changes whose subject starts with
  "Revert". (3) Other source files changed together: the median number of other non-test source
  files in the same change. X2 found this one unfavourable to modular code; it is not a verdict.

## Analysis

`t4_analyze.py`, committed with this document, is run unchanged. Intervals are percentile intervals
from 5,000 resamples of repositories, seed 20261218.

- **A.** `exp(mean d)` over usable pairs.
- **B.** Over the refactor files of usable pairs, ordinary least squares of `ln r` on the score
  change in units of 5 points. Model 1 has no covariates. Model 2 adds the change in ln(lines) of
  the file at the event, ln(lines before) and a Python flag. The reported number is
  `exp(coefficient)`: the factor on `r` for each 5 points gained.
- **Pre-trend check.** For pairs where both files have at least 4 changes in the before window, each
  before window is split into its older and newer half (a middle change is dropped), and the same
  `d` is computed on newer over older. The interval of `exp(mean d)` must contain 1. With fewer than
  60 such pairs the check is "not readable" and the verdicts are reported with that caution.
  If the check fails, the analysis is repeated once on pairs whose two before sizes are within a
  factor of 2 of each other; if it fails there too, or fewer than 120 pairs remain, A and B are
  "no verdict".

## Verdicts

| question | result | verdict |
|---|---|---|
| A | estimate at most 0.90 and upper bound below 1 | smaller after cleanup |
| A | estimate within 0.90 to 1.10 and interval inside 0.85 to 1.18 | no difference |
| A | anything else | not shown |
| B | model 1 and model 2 both at most 0.95 with upper bound below 1 | score gain goes with lower cost, beyond size |
| B | model 1 only | explained by size |
| B | anything else | not shown |

Fewer than 120 usable pairs: no verdict for both, and the expansion rule applies. When A is not
"smaller after cleanup", B's result is recorded as a reference number and not as a verdict.

## Expansion (only if usable pairs are fewer than 120)

More cleanup commits are mined with V2c's rules from repositories not used before, commits from
2024-01-01 to 2026-03-31, labelled and checked as in V2c (blind re-check at least 85%), scored with
the pinned local engine. This costs about US$5 to 10 and is asked of the owner first. Pairs already
collected stay.

## Pre-declared actions

| result | action |
|---|---|
| A smaller, B beyond size | recorded as the first history-based support for the goal; any public wording is the owner's decision |
| A smaller, B not | the cleanup flow stays; "a higher score makes the next change easier" is not said |
| A no difference or not shown | recorded beside S1 (1.08, not shown); this line of measurement (changed lines) stops |

## Committed data

Identifiers, numbers and flags only: repository, commit id, path, dates, counts. No source code, no
commit subjects, no author names or addresses. `t4-files.csv` has one row per event file,
`t4-commits.csv` one row per window change.

## Limits

- Observational. Cleanups often come just before larger work on the same file, which makes later
  changes larger for a reason that is not the cleanup. The control file and the pre-trend check
  cover part of this.
- Changed lines are a proxy for effort (the literature gathered on 12-09 gives a correlation of
  about 0.59 with time).
- Events from late 2026 have short after windows and mostly drop out.
- The three sets were scored at different times (V2b on the production engine of 12-09, V2c and DT
  on the local engine at app 81171d0). Score changes are within one file and one engine.
- Only files that already existed are followed back; code that a later commit moves out of the
  family is not followed.
