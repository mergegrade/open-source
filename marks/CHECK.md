# Mark tracker: tool check by two readers (stage 0)

Written 2026-12-18, before the pool below is collected and before any reader sees an item.
The tracker (`marks.py`, `marks.mjs`, `py_marks.py`, `marks_git.py`) is used by experiments 2
and 3 of the 12-18 plan only if it passes this check.

## What is checked

The six rules are deterministic, so whether a rule fires is not in question. What can go wrong
is the tracking: giving a mark to the wrong commit (code that was only moved or renamed), and
losing a mark over time (a function that was renamed or moved reads as "fixed" or "deleted").
The readers judge exactly those claims.

## Pool

- Repositories: the dev repositories of S3 (`s3/s3-sample.csv`, role `dev`), in file order: the
  first 18 of group `js` and the first 12 of group `py`. The other 20 dev repositories are kept
  for the retry.
- History: shallow clone since 2025-06-01, first-parent history of the default branch. Commits
  dated up to 2026-06-15 (so each has at least six months of later history); when there are more
  than 30, 30 evenly spaced ones by position. A commit touching more than 50 files is not read.
- For each commit: `marks_git.commit_marks` (marks introduced against the first parent), and
  for each record `marks_git.record_state` at the clone's HEAD (the head sha is recorded).
  For the first kind of control, up to 3 marks per commit that the parent version already had,
  in a function the commit changed (`kept` rows).
- The pool file `check-pool.csv` holds ids and numbers only: repository, commit, head, path,
  rule, a hash of the function name, line numbers, counts, moved flag, state.

## Items (50)

Picked from the pool by `check_pick.py`, seed 20261218, at most 2 items of one kind from one
repository, rules taken in turn so no rule fills a kind while another has candidates.

| kind | n | the tool's claim |
|---|---|---|
| introduced | 20 | this commit wrote this mark (not moved; record count 1, before 0) |
| fixed | 10 | at HEAD the same function is still there and the mark is gone |
| deleted | 10 | at HEAD the function (or its file) is gone |
| control: not introduced | 5 | a mark that the parent version already had, claimed as introduced by this commit |
| control: not gone | 5 | a mark the tool says remains at HEAD, claimed as fixed |

The controls are false by construction; a reader does not know which items are controls. Items
are shuffled with the same seed and carry no kind beyond the claim's wording.

## Readers

Two readers on the Mac mini, each alone with a clone of the repository and a shell: Aside CLI
(Claude Opus) and codex. Each item is one fresh session. The reader gets the repository folder,
the commit, the head sha, the file path, the line range at the commit, the rule in plain words
and the claim, and answers `RIGHT`, `WRONG` or `CANNOT_TELL` with one sentence.

Claim wording:

- introduced: "Commit S made the code at P lines A-B have this problem. Before S, this function
  did not have it, and S did not merely move or rename code that already had it."
- fixed: "At S, the code at P lines A-B had this problem. At H the same function still exists
  (the file may have been renamed) and the problem is gone from it; it did not just move into a
  renamed or split-off copy that still has it."
- deleted: "At S, the code at P lines A-B had this problem. At H that function no longer exists
  in the repository; it was not just renamed or moved elsewhere with essentially the same body."

The readers are told that the linter's measurement itself is not in question (for example that
a function has cognitive complexity over 15), only whether the claim about this commit and this
function holds.

## Verdict

- An item is **confirmed** when both readers answer `RIGHT`. `CANNOT_TELL` or a failed session
  counts as not confirmed.
- **Readers usable:** each reader answers `WRONG` on at least 8 of the 10 controls. Otherwise
  the reading says nothing about the tool and the verdict is "not readable"; the readers'
  prompt may be fixed once and all 50 items read again.
- **Pass:** readers usable and at least 34 of the 40 real items confirmed (85%).
- Reported next to it, no threshold: confirmed share by kind (introduced, fixed, deleted) and by
  rule, and the two readers' agreement.
- **One retry.** On a fail the tracker may be changed once, a new pool is collected from the 20
  remaining dev repositories and 50 new items are read. A second fail stops experiments 2 and 3
  as designed; what the readers found wrong is reported.
- A kind that cannot be filled from the pool (fewer candidates than its n) is filled as far as
  it goes and the shortfall is reported; the pass line stays 85% of the real items read, and
  below 30 real items the verdict is "not readable".

## Not committed

No source text, diffs, commit subjects, author names, function names or reader prose. The
readers' answers are committed as item id, reader, answer.
