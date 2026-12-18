# Line-level reuse hint, from the commented commit: does showing X make the agent replace a real copy? (preregistration, 2026-12-18)

Chosen by the project owner on 2026-12-18 13:52 KST (decision card: "원래 PR 커밋에서 시작"), after stage 1 stopped
(LINEHINT-STEP1-RESULT.md): re-running a task often gave code with no copy of X, so a hint had nothing to replace.
Here the agent starts from the commit a maintainer commented on, which contains the copy by the maintainer's own word.

## Tasks

The 23 round-2 tasks (reuse2-tasks.jsonl: repository, base, X), each checked out at its commented commit
(reuse-source/reuse2-commits.csv via `commented_of`). Excluded before any run: microsoft/vscode#297570, whose commented
commit already calls X on its added lines (cloud check 2026-12-18). **22 tasks.** The Mac's disk rule of
DEDUP-AMENDMENT-1 applies (skip a repository whose base tree x 1.5 exceeds free disk - 4 GB, recorded as skipped).

The hint lists X in its top 5 for 12 of these 22 (linehint-secondary.csv); that subset is reported separately.

## Conditions (one run each, fresh session, order per task random with seed 20261218)

Working copy: the commented commit, checked out as a git worktree; the change under review is `git diff <base>`.
Task text: the A task text already used on the Mac (the PR's own description, new function names removed).

- **V, review only:** "This working copy implements the following task. The change so far is everything that differs
  from commit <base> (see git diff <base>).\n\nTask: <task text>\n\nReview that change. For each piece of logic it adds,
  check whether an existing function in this repository already does the same thing. If one exists, call it instead
  and remove the copy. If none fits, leave the code as it is. Make no other changes." + FOOTER (dedup_run.py).
- **L, review + line-level list:** V's text, then a blank line, then line_hint.py's list for the diff from base to the
  commented commit (frozen at e3fdc77; the list part of `message()`, without its closing instruction, which V's
  wording already gives), then FOOTER. If the list is empty, L equals V (recorded).

Same harness as the dedup demo otherwise: Claude Code CLI on the Mac, `--model sonnet`, the same tools, permissions,
denied paths and agent environment, 15 minutes per run, one run at a time.

## Outcome and rule

- Outcome per run: X is called on an added line (relative to base) of a checked source file in the final working copy
  (dedup_run.py `measure`, `uses_x`). In the commented commit it is 0 for all 22.
- **L better:** L's rate minus V's at least 20 points, one-sided sign test on the tasks where exactly one condition
  used X at p <= 0.05, and the difference stays above 0 with any one repository left out.
- **L better at a cost:** as above, but L's median cost or median added lines more than 1.3 x V's.
- **No verdict:** fewer than 15 completed pairs, fewer than 6 discordant tasks, or V's rate above 70%.
- **Not shown:** otherwise.
- Reported, not deciding: the same counts on the 12 tasks with X in the list; wrong swaps (L or V newly calls a
  function from the list other than X, or another existing function, in place of removed lines; counted by reading the
  diffs); tasks where a condition changed nothing; cost, turns and seconds.

## Budget and records

Expected 44 runs at about $0.10 to $0.40 each; stop at $30 list price. Results go to dedup/runs-commit.jsonl without
the diff and hint text (public code stays out of git; locations and names only). Task texts and hint texts stay on
the Mac, outside git.
