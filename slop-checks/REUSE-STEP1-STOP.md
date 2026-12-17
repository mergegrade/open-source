# Reuse list experiment: stop at step 1 (Q1), 2026-12-17

REUSE-PREREGISTRATION.md (90f1eb1) says: stop and report if fewer than 25 tasks remain after step 1.
**11 tasks remain**, so the experiment stops here. No list was built (step 2), and no agent ran.

## Counts (59 agreed `function` comments)

| outcome | comments |
|---|---|
| X accepted: agreed name, newly called by the PR's final code | 7 |
| X accepted: no agreed name, the reader picked an F name the comment describes | 4 |
| agreed name, but not in F | 25 |
| no agreed name, F empty | 7 |
| no agreed name, no F name the comment describes (2 in Rust or C# files) | 15 |
| commented commit not fetchable (check C) | 1 |
| task dropped because its text names X | 0 |
| **tasks** | **11** (Q1 needs 25) |

Of the 25 "agreed name, not in F": 10 name a function that exists at base and the final code simply does not
call it anew (in 3 the PR's final head is the commented commit itself, so the request was never acted on in the
PR; in the others the reuse was left for later or done another way, for example azure-sdk-for-java changed
`downloadStreamWithResponse`, which the agent already called, instead of calling it anew). 15 name something that
is not a function of 3+ lines in a checked path at base: added by the PR itself (word-to-markdown
`validateFileExtension`, vscode-bookmarks `shouldConfirmClear`), a test helper (firecrawl `crawlStart`), a library
function (outline `isHexColor`), a short method or a file outside checked paths, or code in C# (4 typespec and
copilot-sdk comments).

Even counting every agreed name that exists at base as X, without the final-code check, there would be at most
7 + 10 + 4 = 21 tasks, still under 25. The stop does not depend on how strict the final-code check is.

## Deviations from the preregistration (none change the count)

- The preregistration says all 59 PRs were merged. In the AIDev snapshot 14 are not (5 still open, 9 closed
  unmerged). F was taken from the PR's final head (refs/pull/N/head) for all of them, as written.
- Linked issue text came from the AIDev `issue` table (snapshot of GitHub), as title + body; no live GitHub fetch
  was needed for the 11 tasks.
- F counts calls on added lines of all source files, tests included (a test calling X is reuse); X itself must
  still be defined in a checked path, as written.
- azure-sdk-for-java#46646 had no base in check C's targets; its base is the parent of the PR's first commit
  (the feature branch tip), from AIDev pr_commits.

## Files

reuse_prepare.py (F per comment) -> reuse-f.csv; reuse_x.py (X and reasons, reader decisions inline) ->
reuse-x.csv; reuse_bodies.py, reuse_text.py, reuse_tasks.py -> reuse-tasks.csv (task texts in reuse-tasks.jsonl,
not in git); reuse_lib.py (call names on lines, signature, doc line; for step 2, unused).

## What this says

The 59 comments are a weak source of tasks with a checkable reuse answer: in most of them the PR never shows the
reuse the maintainer asked for, or the named function is not an existing function. A new attempt needs a different
task source, for example PRs whose final code newly calls an existing function after a reuse comment (searched
directly for that, not through the duplication comments of 1c), or planted tasks where a helper is removed from a
caller and the agent is asked to re-add the behaviour. Either is a new preregistration.
