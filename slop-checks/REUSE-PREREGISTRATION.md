# Reuse list experiment (preregistration, 2026-12-17)

Plan doc: "재사용 목록 실험 설계: 쓰기 전에 기존 함수를 알려 주면 다시 만들기가 줄어드나" (Claude Docs). Approved
2026-12-17 with conditions N and L only and Claude Code's Sonnet as the agent. Follows the post-hoc checks 1, 1b,
1c, C (SLOPC-DEV-STOP.md) and C2 (SLOPC2-STEP0-STOP.md).

## Hypothesis

H-L: given, before the task, a list of 30 existing functions related to the task (L), a coding agent calls the
existing function X that a maintainer pointed at in at least 20 percentage points more tasks than without the
list (N).

## Tasks (step 1, cloud, no agent)

Source: the 59 agreed `function` comments of slopc-kinds-agreed.csv (dev and eval alike; this experiment measures
agent behaviour, not a check, so the split of check C does not apply). Per comment: repo, PR, commented commit
(head of slopc-*-targets) and start commit (base of slopc-run-dev-targets.csv / slopc-eval-targets.csv).

Ground truth X, from two sources:

1. Name: the agreed non-empty `named` of slopc2-shape-agreed.csv.
2. Merged code: the PR head at merge (refs/pull/N/head; all 59 PRs merged). F = names called on lines the merged
   head added relative to base, minus names called on lines the commented commit added relative to base, kept only
   when a function of that name exists at base (slopc_functions.extract, any checked path of the language family).

X is accepted when: the name is in F (case-sensitive; for a dotted name, its last segment); or there is no agreed
name and F has exactly one function, which one reader (Claude, recorded in reuse-x.csv with a one-line reason)
confirms matches the comment; or there is no agreed name, F has several, and that reader picks one the comment
clearly describes. Otherwise the comment is dropped (reason recorded). X must exist at base.

Task text, first available:

1. the "Original prompt" block of a Copilot PR body;
2. the body of an issue the PR body says it fixes/closes/resolves (fetched from GitHub);
3. the PR title and the first paragraph of the PR body, with every name of a function the PR added (new at the
   commented commit relative to base) replaced by "a helper".

A task whose text contains X's name (word match) is dropped. Text longer than 6,000 characters is cut there.

Q1: stop and report if fewer than 25 tasks remain.

## Lists (step 2, cloud, no agent)

Index: check C's (slopc_run.py Store, slopc_functions.extract, jina int8 seq 128) over the base tree, every
checked path of every language family present, test/generated/vendor paths excluded as in check C, every function
with at least 3 lines (callable or not). Query: the task text embedded with the same model. L list: the 30 nearest
functions by cosine, written one per line as `path:line  name(params)  - first doc comment line` (doc line empty
when none, cut at 100 characters).

Q2: stop and report if X is in the L list for fewer than 50% of tasks. The list size (30) and the query (task text
as is) are fixed here and not tuned. Reported: X's rank, share in top 10, 30, 100.

## Runs (steps 3 and 4, Mac)

Prompt N = task text + footer. Prompt L = list preamble + task text + footer.

List preamble:

    Existing functions in this repository that may be relevant to this task
    (path:line  name(params)  - first line of its doc comment):
    <30 lines>
    Before writing a new helper, check whether one of these already does the job and use it if so; ignore the
    ones that do not fit.

Footer (both):

    This run is unattended: nobody will answer questions. Make the change in this working copy. Do not install
    dependencies, run package managers or builds, or use the network; you may read and search files and use git.
    Stop when the change is done.

Agent: Claude Code CLI on the Mac, `--model sonnet`, new session per run, no user settings, plugins, MCP servers
or slash commands (as slopc_judge.py), tools Read, Glob, Grep, Edit, Write, MultiEdit and Bash limited to git, ls,
cat, head, tail, find, grep, wc; working copy = a fresh shallow checkout of base; 15 minutes per run. Recorded:
final diff, cost, turns, seconds, files read, exit status.

Order: seed 20261223. Pilot = 5 tasks drawn first; the rest in shuffled order; within a task N and L run back to
back in a seeded order. The pilot may change the list preamble or footer once (an amendment before step 4);
pilot tasks are excluded from the verdict. Stop and report when the Mac's usage limit is reached or free disk is
under 4 GB.

Valid run: exit ok within the limit, a non-empty diff in checked source paths, and at least one file the merged
PR changed is changed.

## Outcome and verdict (step 5)

Uses X: an added line of the run's diff calls X (`X(`, generic arguments allowed), imports X, or references it as a
method reference (`::X`). For names of 4 characters or fewer, or names defined more than once at base, one reader
confirms the reference resolves to X (recorded).

Paired over tasks valid in both conditions (pilot excluded):

| verdict | condition |
|---|---|
| L better | rate(L) - rate(N) >= 0.20; among tasks where exactly one condition uses X, L wins with a one-sided exact sign test p <= 0.05; the difference stays > 0 with any one repository left out; median cost and median added lines of L <= 1.3x N |
| L better at a cost | as above but cost or added lines > 1.3x |
| N better | the mirror rule |
| not shown | otherwise |
| no verdict | fewer than 20 valid pairs, fewer than 6 discordant pairs, or rate(N) >= 0.70 (Q3) |

Reported only: effect where X was in the L list vs not; C2 fit `change` tasks separately; by task-text source;
whether the agent read X's file; new functions added; added lines; cost.

## Cost

About 80 runs (N, L, pilot), 4-7 hours on the Mac, US$40-120 at list prices on the Mac's Claude login.
