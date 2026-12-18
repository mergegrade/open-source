# Dedup demo: what makes a coding agent reuse an existing function (preregistration, 2026-12-18)

Asked by the project owner on 2026-12-18: research and demonstrate ways for an agent to write as little duplicate code
as possible. This joins the Mac's planted-task design with the coordinator's post-write hint (dedup_hint.py, c35622c).
Earlier rounds measured checks after the PR (1, 1b, 1c, C, C2) or a list given before the task (REUSE round 1 and 2);
both stopped. This one changes what the agent is told or shown at write time and after its first draft.

## Background (what is known)

- Agent PRs carry more redundant functions than human PRs: highest new-to-existing function similarity 0.287 vs 0.153
  (Python, crewAI; "More Code, Less Reuse", MSR '26, arXiv 2601.21276).
- RepoReuse (arXiv 2609.35357): over five turns, agents reuse repository code less and redefine more; a list of the
  interfaces of earlier functions roughly doubled self reuse (30% to 68%), while full source did not help.
- REUSE round 2 here: a list chosen from the task text found X in the top 30 for 4 of 23 tasks; the same retrieval run
  on the agent's own draft found it in the top 5 for 11 of 23 (c35622c). So a hint after a draft can reach X where
  one before the task cannot.

## Hypotheses

- H-I: one sentence asking to search for and call existing functions (I) raises use of X over the plain task (N).
- H-R: asking the agent, after its draft, to review its diff for re-implemented logic (R) raises use of X over N.
- H-H: showing the agent, after its draft, the 5 existing functions with the most identifier words in common with each
  function it wrote (H, dedup_hint.py) raises use of X over N.

## Task sets (verdicts separately per set; pooled results reported for reference only)

**P, planted (42 tasks, built before any agent run, `plant_tasks.py`, seed 20261218).** Seven TypeScript/JavaScript
repositories already cloned on the Mac (~/r5-data/clones, one commit each). A pair (C, X): C a function of 8 to 60
lines in a checked source path whose name is defined once in the repository; X a plain function (not a method)
defined once, at least 5 lines, callable from another file, in a different file, name of 5+ characters; C calls X as a
bare name. One task per X and per C file, up to 6 per repository in seeded order. Planting: C's body becomes
`throw new Error("not implemented")`, and X's import is removed when nothing else in the file uses X (20 of 42 files
still use X elsewhere: reported as a stratum). The planted state is committed as the task's base. Task text: "In
`<path>`, the function `<C>` currently throws "not implemented". Implement it. What it must do: <description>", where the
description is written by the Claude Code CLI (haiku, isolated) from C's original code, told to describe behaviour and
not name any function it calls; a description naming X was dropped (1). Order: tasks-P-order.txt (seed 20261225).

**A, actual (23 tasks).** The 23 agent PRs where a maintainer asked to use an existing X and the PR's final code calls
it (REUSE round 2, reuse2-tasks.csv): base commit as recorded, task text as given by the coordinator (new function names
already removed), X as recorded. Each repository is fetched shallowly at its base only and deleted after its tasks.
Disk rule (fixed now): before fetching, a repository whose GitHub API `size` exceeds (free disk - 4 GB - 1 GB margin)
is skipped and recorded as skipped; microsoft/vscode is expected to be skipped. A runs after its texts arrive.

## Conditions

All runs: Claude Code CLI 2.1.339 on the Mac, `--model sonnet`, JSON output, no user settings, MCP servers, plugins or
slash commands (the repository's own CLAUDE.md, if any, still loads, the same in every condition), tools Read, Glob,
Grep, Edit, Write and Bash limited to read-only git and ls/cat/head/tail/find/grep/wc, edits accepted, 15 minutes per
run, one run at a time. Every prompt ends with the unattended footer (dedup_run.py FOOTER: no installs, builds or
network). Working copy: a git worktree of the task's base.

- N: task text + footer.
- I: task text + "Before writing new logic, search this repository for an existing function that already does it, and
  call that function instead of re-implementing it." + footer. New session.
- R: N's session continued (`--resume <N session> --fork-session`) from N's final working copy: "Review the change you
  just made (git diff). For each piece of logic you added, search the repository for an existing function that already
  does the same thing. If one exists, call it instead and remove your copy. If none fits, leave your code as it is.
  Make no other changes." + footer.
- H: as R, but the message is dedup_hint.py's output on N's final working copy against the base (top 5 by BM25 per
  added or mostly rewritten function), + footer. If the tool finds no new function, H equals N (recorded).

R and H start from the same N draft (the working copy is restored to N's end state before each).

## Outcome

Uses X: some line the run added (relative to the base; all checked source files, untracked files included) holds a
call whose name is X (reuse_lib.calls_on_lines). Valid run: exit without error within 15 minutes and, for P, C no longer
throws "not implemented". Reported, not judged: added lines, cost (total_cost_usd), time, turns, whether X was in H's
list, the x_in_file stratum. Existing tests are not run: the footer forbids installs and the Mac has under 5 GB free.

## Verdicts (per set, each of I, R, H against N, paired over tasks valid in both)

| verdict | condition |
|---|---|
| better | rate(cond) - rate(N) >= 0.20; one-sided exact sign test over tasks where only one of the two uses X, p <= 0.05; the difference stays > 0 with any one repository left out |
| better at a cost | as above, and median cost or median added lines of cond > 1.3x N |
| worse | the mirror rule |
| not shown | otherwise |
| no verdict | fewer than 15 valid pairs, fewer than 6 discordant pairs, or rate(N) > 0.70 for the set |

Pilot: P tasks 1-3 and the first 2 A tasks, all four conditions. The pilot may change the wording of I, R or H once
(amendment committed before the main run); harness bugs may be fixed without counting as a change. Pilot tasks are
left out of the verdicts.

## Cost and stops

At most US$120 at list prices for the whole demo (Mac Claude login). The runner stops if free disk falls under 4 GB.
After the pilot, the cost per task is extrapolated; if P and A together would pass US$120, the main run is cut to fit
by running P tasks in their seeded order until the P share is spent, and the cut is reported. Progress is reported
about every third of the main run.

## Files

plant_tasks.py, dedup_run.py, dedup_hint.py (c35622c), reuse_lib.py; dedup/plant-tasks.csv (tasks, without planted
text), dedup/tasks-P-order.txt; results dedup/runs.jsonl (one row per run, diffs cut at 20 kB).
