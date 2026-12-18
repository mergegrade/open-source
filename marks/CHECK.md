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

## Amendment 1 (2026-12-18, before the items are picked and before any reading)

Two changes, made while the pool was being collected and before `check_pick.py` was run.

1. **Readers get no shell.** The text above gave each reader a clone and a shell. Earlier reader
   runs in this project (S3) kept readers without tools, because the material is code that
   strangers wrote and a reader with a shell could be steered by it. The same holds here. Each
   prompt is built by `check_prompts.py` from a clone and carries what the claim needs: the code
   at S, the function of the same name in the parent version and the file's diff (introduced),
   or the function of the same name at H (fixed, deleted), where the function's name appears
   elsewhere in the repository (parent version or H, up to 15 lines), and for a deleted claim the
   three functions of the later file that share the most words with the code at S (a neutral
   lookup, so a reader can see a renamed or split-off copy). The operator reads every
   prompt in full before it is sent, as in S3 (`check_read.py` refuses otherwise).
2. **Items are marks inside functions.** File-level marks (file over 400 lines) and marks outside
   any function (an unused import, a top-level `any`) have no function that could be mis-tracked,
   which is what this check is about, and a prompt cannot show them usefully. They are left out
   of the items; the pool still holds them. What the check says therefore covers function-level
   marks only, and that is reported with the verdict.

Limit that follows from 1: a reader sees where a name appears and the nearest functions of the
same file, not the whole repository, so a function that was moved to another file under a new
name can still read as deleted. Such a case counts for the
tool when both readers accept it; the check cannot see it.

## First check: fail (2026-12-18)

`check_verdict.py` on the committed answers (b516563): 15 of 40 real items confirmed (34
needed). By kind: introduced 13 of 20, fixed 2 of 10, deleted 0 of 10. Controls rejected: Aside
10 of 10, codex 9 of 10, so the readers were usable. Aside answered 39 of 50 items (a call in
which the reader used a tool is thrown away; 11 items were lost twice), codex all 50.

What the readers found, by cause (the operator's reading of their answers; no reader prose is
kept here):

- **Tool, losing a function.** A function that still existed at H under another qualified name
  (an anonymous callback whose title changed, a method renamed from `_x` to `#x`, a renamed
  enclosing scope) read as deleted, and the same on the commit side read as introduced.
- **Tool, a mark that moved.** Marked code that was moved into another function, or a variable
  that was only renamed, read as fixed in the old place and as introduced in the new one.
- **Prompt.** For fixed and deleted claims a reader saw the function of the same name at H and a
  word search, which is not enough to rule a move in or out: many `cannot_tell`. The word search
  was noise for common names (hundreds of lines, most of them in vendored bundles).
- **Readers.** A few miscounts of a measurement (a function of exactly 60 lines, nesting depth).

## Amendment 2 (2026-12-18, the one retry; before the retry pool is collected)

The retry the Verdict section allows, with the tracker changed once. Everything not named here
stands: the retry pool is the other 20 dev repositories (`check_pool.py --retry`), 50 new items
by the same picking rule and seed, the same two readers, the same pass line (readers usable,
at least 85% of the real items confirmed), and a second fail stops experiments 2 and 3 as designed.

### Tracker

1. **Same function.** A function is the same one in another version when it has the same
   qualified name, or else the same body hash (`marks.same_function`).
2. **Code search.** When the function is not found that way, or the mark is gone from it, its
   up to 3 longest distinct lines (trimmed, 25 to 200 characters) are searched as fixed strings
   in the code files of the other revision, vendored and built folders left out (`node_modules`,
   `.yarn`, `dist`, `build`, `vendor`, `third_party`, `.next`, `out`, `*.min.js`). A function
   that contains at least 2 of them is a holder; per file the one with the most, over the 5
   files with the most. A function with fewer than 2 such lines is not searched for.
3. **Later state** (`marks_git.locate_later`). A fourth state, `elsewhere`, beside remains,
   fixed and deleted: the mark is gone from the function, or the function is gone, and a holder
   carries the same mark (same rule and detail). It is neither fixed nor deleted. A holder does
   not count when a function of its name already held those lines at S (a sibling is where
   similar code was, not where the code went), nor, for a function that still exists, when the
   holder already carried the mark at S. A function that is gone by name and body but has a
   holder without the mark is fixed, compared with that holder. When there is no holder and the
   file has exactly one function of the same own name, as it had at S, that one is the function
   (its scope was renamed). Otherwise deleted. A callback whose name is only its position
   among its siblings (`then()#2`) is not taken as the same function by that name when the
   function of that position holds none of the longest lines and another function holds them.
4. **Introduced side** (`marks_git.came_from_elsewhere`). A record is `moved`, not introduced,
   when a function of the parent revision holds the marked function's longest lines and carries
   the mark, and the commit took the mark away from it (its file is gone, or it carries fewer).
   A holder the commit left as it was is a copy's source, and a copy stays new code.
5. **Renamed detail.** A function's introduced marks of a rule are at most the rise of its marks
   of that rule in all, so an unused variable that was only renamed is no new mark.
6. The pool leaves out the head commit itself (its later state would be read at the same
   revision). New pool columns: `elsewhere`, and how and where the later function was found
   (`via`, `at_path`, `at_start`, `at_end`).

### Items

Rows with `elsewhere` are no items (not fixed, not deleted, and "remains" controls stay marks
found in the same function). The share of introduced records in each later state, `elsewhere`
included, is reported with the verdict.

### Prompts

- The reader is told to use no tool and to answer `cannot_tell` when the material is not enough.
- Fixed and deleted claims show the function the tool compared with at H, at the recorded place,
  with how it was found (same name, same body, same own name, longest lines), in place of the
  lookup by name; or that the tool found none.
- Every claim shows the longest lines of the code at S, where they are found in the other
  revision (H, or the parent of S for an introduced claim; up to 15 places) and up to 3 functions
  that hold at least 2 of them (80 lines each). This replaces the "most shared words" lookup of
  Amendment 1, which looked only in the same file.
- The word search leaves out vendored and built folders and is not shown for a word on more
  than 40 lines.
- Each function shown carries its line count and an approximate count without blank and
  comment-only lines; the rule wording says how the linter counts (length without blank and
  comment lines; a finding belongs to the innermost function).
- Claim wording now allows what the tracker now follows: "fixed" says the function may be under
  another name or in another file; "deleted" says no function at H is this one under another
  name or in another file with largely the same code; "introduced" says a new name, file or
  enclosing scope for code that had the problem is not a new problem.
- Aside's stderr is kept beside the answers (outside this repository), so a discarded call can
  be looked at.

### Where it runs

The retry pool is collected in the cloud: the Mac mini has no interpreter with complexipy 9.0.0
and ruff 0.17.6, and nothing is installed there without the owner's word. Prompts are built and
read on the Mac mini as before (the prompt builder runs no Python rule).

Limit that stays: the code search needs two long lines. A short function that was renamed and
moved to another file at once still reads as deleted; the readers now see the same search, so
such a case is neither caught nor counted against the tool.

## Retry: fail (2026-12-18). Experiments 2 and 3 stop as designed

`check_verdict.py --retry` on the committed answers (f2b0f94): **25 of 40 real items confirmed
(34 needed)**. Both readers answered all 50 items and rejected all 10 controls; they agreed on
40 of 50. No Aside call was thrown away for tool use (23 in the first check).

| kind | confirmed | first check |
|---|---|---|
| introduced | 18 of 20 | 13 of 20 |
| fixed | 3 of 10 | 2 of 10 |
| deleted | 4 of 10 | 0 of 10 |

By rule: unused name 5 of 8, cognitive complexity 3 of 8, type bypass 6 of 8, nesting 5 of 8,
long function 6 of 8. A reader answered `wrong` on 9 real items; the other 6 misses are
`cannot_tell`.

The 15 misses by cause (the operator's reading; no reader prose is kept here):

- **Tool lost the function, 4** (3 deleted, 1 fixed). Three functions were moved to a new file
  under the same name with a changed body and fewer than two of their longest lines intact, so
  neither the body hash nor the code search found them; the word search in the same prompt
  showed them. One position-named callback was paired with an unrelated callback.
- **Mark moved, 4** (3 fixed, 1 introduced). The function became a short wrapper and the work
  went to a helper, or the code was wrapped in a new inner function; the readers took the
  problem to have moved with the code. One introduced item was code split off a larger function.
- **Prompt lacked evidence, 5.** Two project names were hidden as "common words"; a helper the
  work went to was not shown; a parent version was shown in part.
- **Reader, 1** (a function of exactly 60 lines), **other, 1** (a cast replaced by a type-ignore
  comment: another detail of the same rule in the same function).

Later states of the retry pool's introduced records at HEAD, as the tracker reads them (736
records, 42 of them moved by their commit): remains 521, fixed 65, deleted 161, elsewhere 35.

What follows, as written before the pool: the tracker is not used by experiments 2 and 3, and
those experiments stop as designed. No further change to the tracker is read under this check.
The one part the readers confirmed at the pass line's level is the commit side ("this commit
introduced this mark", 18 of 20 in the retry); it was not a verdict of its own and carries no
claim. Following a mark forward in time (fixed, deleted) was confirmed on 7 of 20 and is the
part that does not hold: a function that is renamed, split or moved with a changed body cannot
be told from a deleted or a fixed one by name, body hash and long lines alone.

Owner's decision after the retry (2026-12-18): the line ends here. Experiments 2 and 3 are not
run, and no file-level or repository-level redesign of them is made.
