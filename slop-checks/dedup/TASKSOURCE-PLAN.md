# New reuse tasks: count two sources before building anything (plan, 2026-12-18)

Asked by the project owner on 2026-12-18 23:33 KST (decision card: "사람 PR 리뷰에서 새 과제 캐기"), after five
candidate-search methods were all tuned and judged on the same 22 AIDev tasks (PARTS-RESULTS.md, 60ee542) and AIDev
caps such tasks at 24. This step only counts candidates; no agent runs and no model calls. What to build from them is
decided after the counts.

## Repositories

Public GitHub repositories whose main language is Python, TypeScript or JavaScript (MergeGrade's languages), at least
1,000 stars, pushed in 2026, not archived, not forks; the 300 with the most stars. The repositories of the 22 tasks are
left out, so those tasks stay a final check. Bot accounts (login ending in `[bot]` or `-bot`) are left out as PR authors
and commenters.

## Source R: review comments that point to an existing function

1. PR review comments created 2025-07-01 to 2026-12-15 (`repos/{o}/{r}/pulls/comments`, sorted by creation, paged with
   per_page=100&page=N).
2. Text filter (case-insensitive): "already (have|exists?|exist|implemented)", "use (the )?existing", "there('s| is) (a|an)
   (existing )?(helper|util|function|method)", "reuse", "duplicate(s|d)? (of|the|existing)", "we have .{0,40}(helper|util|
   function|method)", "instead of (re)?implementing".
3. Machine check, all must hold: the comment names an identifier in backticks or followed by `(`; a function or method
   with that name exists at the PR's base commit outside the PR's changed files; the PR was merged; the merged code calls
   that name on an added line in the file the comment is on.
4. Counted: comments matching the filter; comments passing the machine check (one per PR); repositories they come from.

## Source M: merged PRs that newly call a short existing function

1. In 50 of the 300 repositories (every sixth by star rank), up to 40 PRs merged in 2026 with 10 to 400 added non-test
   lines, by non-bot authors.
2. Counted as a candidate if an added non-test line calls a function or method that exists at the base commit, has a
   body of at most 20 lines, is defined in a file the PR does not change, and was not called anywhere in that file at
   the base. One candidate per PR (the shortest such function).
3. Counted: candidate PRs and repositories. Whether an agent would rewrite X instead of calling it is not checked here;
   that needs agent runs and its own approval.

## Records and limits

Git gets only repository, PR number, comment id, X's name, file path and counts (dedup/tasksource-*.csv). Comment
text and code stay on the Mac outside git. GitHub API only, under its rate limit; repositories fetched at depth needed
for the base and merge commits and deleted after use; the 4 GB disk guard holds. Expected cost: no model spend.

## Reading fixed in advance

Source R with at least 200 machine-confirmed PRs is enough to split into a development half and an evaluation half of
100 each. Fewer than 100 means R alone cannot replace AIDev. Source M is reported for size only; its validity (would
a maintainer have asked for X) is open.

## Amendment 1 (2026-12-19, after the partial count in 39dd3b3, before resuming)

The first run read ranks 1 to 4 only (about 4 repositories an hour; the largest have 15k to 46k comments) and its
27 machine-confirmed R PRs were mostly coincidental common names. Counting rules change as follows; the reading fixed
in advance is unchanged, and the partial count is kept as a record but recounted under these rules.

- R reads at most the newest 2,000 review comments per repository (sorted by creation, newest first), so all 300 are
  reached.
- R's machine check also requires: the commented file and X's defining file are source files (not tests, docs,
  Markdown or generated files); X's name has at least 5 characters and is not one of a fixed list of generic names
  (get, set, add, send, copy, text, count, counts, entries, toString, realpath, run, call, apply, update, render, init,
  main, parse, load, save, open, close, read, write, value, values, keys, items, push, pop, map, filter, find, join,
  split, format, print, log); and the merged code calls X within 30 lines of the commented line in the commented file.
  Excluded counts are reported per rule. X's body length is reported, not capped.
- M lists merged PRs with the search API (`repo:<r> is:pr is:merged merged:>=2026-01-01`) and stops a repository after
  40 checked PRs or 3 result pages.

## Amendment 2 (2026-12-19, after run 2 in e6c5375; owner's card "머지 PR 쪽 거르고 다시 세기")

Run 2 found 145 M candidates in 320 PRs of 12 repositories, mostly common names (get, resolve, push, filter) and
member calls whose target was not checked. R is left as counted (9 PRs in 72 repositories). M is recounted on the same
12 repositories with these filters, each candidate counted against the first rule it fails:

1. The calling file and X's defining file are source files as in Amendment 1, and X's defining file is not a fixture,
   example, test helper or mock (path parts `fixture`, `fixtures`, `__mocks__`, `mock`, `mocks`, `example`, `examples`).
2. X's name has at least 5 characters and is not in Amendment 1's generic list or in this one: resolve, execute, test,
   error, handle, callback, next, then, catch, emit, dispatch, create, build, fetch, start, stop, reset, clear, check,
   validate. Names of language built-ins (for example `Error`, `Promise`, `len`, `isinstance`) are left out.
3. A member call (`a.x(`) counts only if `a` is `this` or `self` and X is a method of the same class at the base, or
   `a` is a module or namespace imported in the calling file and X is defined in that module at the base. Any other
   member call is left out.
4. One candidate per PR, as before, and at most 5 counted per repository in a separate column (so one repository
   cannot dominate).

Reported: candidates left per rule, clean candidates and their repositories, the share of checked PRs, the capped
count, X's body length, and 10 examples (repository, PR, X) to spot-check.

Reading fixed in advance: if the clean share is at least 10% of checked PRs, a full M scan of the 50 repositories is
expected to give about 200 or more, enough to propose making tasks from M (agent re-implementation, which needs its
own approval). Below 5%, M is not pursued. Between 5% and 10%, the owner decides.

## Amendment 3 (2026-12-19, after the M recount in 3646ee4)

The recount gave 58 clean candidates in 280 checked PRs of 11 repositories (20.7%; 31 with the cap of 5 per
repository, 11.1%; next.js timed out). Reading names and paths, roughly 20 of the 58 bare calls look matched to the
wrong definition (generated API clients, local variables such as a Promise's `reject`, hooks, one of several
same-named definitions). Before the full scan, bare calls get the same kind of resolution as member calls:

- A bare call `x(` counts only if `x` is imported by name in the calling file from a module of this repository whose
  file defines X at the base (relative or package-internal import), or the calling file has no binding of `x` of its
  own and exactly one non-test source file of the same package directory tree defines a function named X.
- A name bound locally in the calling function or file (parameter, variable, destructured binding) is left out.

Then the full M scan: the 50 M repositories (the 11 recounted under this rule, next.js and the other 38 new), up to 40
checked PRs each, 30 minutes per repository, a 10-hour overall stop with a clear partial count. The reading fixed in
Amendment 2 applies to the capped share: at least 10% of checked PRs means propose making tasks from M (agent
re-implementation, its own approval); below 5% means stop; in between the owner decides.

## Amendment 4 (2026-12-20, after the full-scan run in 7a0bad9; owner's card "남은 26곳과 12곳 더 세기")

The run under Amendment 3 stopped at 9.97 hours with 24 of the 50 M repositories tried (20 counted, 4 timed out),
525 PRs checked, 58 clean candidates (11.0%) and 38 after the cap of 5 per repository (7.2%, 11 repositories). That
pool is too small for SIXAIDS-PREREGISTRATION.md (30 development tasks and at least 40 evaluation tasks). The rules of
Amendments 2 and 3 are unchanged; the counting continues as follows.

- Repositories: the 26 of the 50 not yet tried, then 12 more from the same 300: ranks 4, 10, 16, ... (every sixth
  starting at rank 4), the first 12 that are not repositories of the 22 AIDev tasks. The 4 repositories that timed out
  are not retried.
- Each repository runs in a child process that is killed at 30 minutes, so a blocking git command or request cannot
  overrun; a killed repository is reported as timed out and its partial count is not used.
- Overall stop at 12 hours, with a clear partial count. Clones are deleted after each repository; the 4 GB disk guard
  holds.
- Records: dedup/tasksource-m4.csv and dedup/tasksource-m4-repos.csv, locations, names and counts only. The pool for
  SIXAIDS is m3 plus m4, capped at 5 per repository.
