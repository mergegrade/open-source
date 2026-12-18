# Line-level reuse hint, stage 1 result (2026-12-18): stop

Preregistration: LINEHINT-PREREGISTRATION.md (8835c32), tool frozen at e3fdc77 after development (3 of 6, no change).
No agent run, no model call, no cost.

## Primary (decides): A, N diffs

X in the top 5 of a query for **4 of 21** tasks (rule: pass at 11). **Stop: stage 2 is not run.**

- Found: vm0#5971 (rank 1), nansen-cli#93 (2), agor#754 (2), em#3843 (4).
- Among the 17 tasks with a non-empty diff where N did not call X: the same 4.
- Words only, no call sites (ablation): 4 of 21.
- Entries shown per task: median 14, maximum 33. Seconds per task: median 4, maximum 34.
- File: linehint-primary.csv.

## Secondary (reported, not deciding): round-2 drafts

On the code the maintainer actually commented on, X in the top 5 of a query for **13 of 23** (words only 8 of 23;
whole-function BM25 was 11 of 23, the embedding 10 of 23). On the 21 tasks of A alone: 11 of 21. Entries shown per
task: median 27, maximum 35. File: linehint-secondary.csv.

## Reading

- The same tool finds X on 11 of the 21 original drafts but on 4 of the 21 N diffs. In 7 tasks it found X in the
  draft and not in N's diff.
- Three of those 7 N diffs were read. Two contain no code that does X's job: astronomer-cosmos#2467 (N added a small
  skip with no command to run, X = run_command) and vm0#7004 (N called a different existing helper). In the third,
  vscode-bookmarks#837, N did copy X's job in one line (reading a bookmark's line text, X = getLinePreview) inside a
  40-line export block, and the block's other words outweighed it. The other 4 were not read.
- So two things lower the count: in some re-runs the agent did not write the copy the maintainer flagged, so there is
  nothing to find, and a one-line copy inside a large added block is drowned by the rest of the block. This fits N
  using X in only 2 of 21 but is not shown by it.
- What this does not show: whether showing X changes behaviour when a copy exists. That needs tasks where the agent's
  own diff does contain a copy, and finer queries than a whole added block.
