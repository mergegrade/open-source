# Preregistration: S1 (the next change on cleaned code)

Written 2026-12-15 about 13:30 KST, before any task is checked, before any run and before the run
script exists. Step 4 of round 4 (H23 to H27; `results-round4-steps1-2.md`,
`results-h25-check-note.md`). Approved by the project owner on 2026-12-15 12:45 KST (decision
card: "3조건으로 진행").

Known when this was written: H25 (a cleanup read on its own leaves a file blind readers pick, also
with an outside-family reader), R6 (the same cleanup mixed into a small task loses to the focused
change), H23's observational check (new files' complexity follows their directory's files, +0.20
SD), X1 (input tokens on clean against messy code 1.014, no difference shown). Nobody has given an
agent a real task on a file that was cleaned first.

## Question

After a cleanup made as a change of its own, is the next real change to that code cheaper for an
agent to make, and is that change itself easier to maintain? And does cleaning the files next to
the change, without touching the files the change edits, make the new code better?

| | Hypothesis | Comparison | Measure |
|---|---|---|---|
| H26 cost | the next change is cheaper on cleaned files | C against N | cost of the task run |
| H26 quality | the next change is easier to maintain on cleaned files | C against N | blind pair reading of the task change |
| H23 exemplar | new code follows cleaned neighbours | E against N | blind pair reading of the task change |

Three verdicts, no correction for there being three; each is reported with its interval.

## Why pairs on real start states and not ten tasks in a row

The plan the owner first approved was a chain: ten tasks in a row in each of three repositories.
A probe before this document showed it cannot be built from real history. Stacking only the task
commits of one area in time order onto the first one's parent, out of 24 candidates per repository
(fewer where there were fewer): actual 10 applied without conflict (3 of them touching a file an
earlier one touched), Archon 6, betaflight-app 5, firebase-tools 4, folia-major 1 of 18,
canvas-editor 1 of 7. A real commit's tests assume the code the commit started from; on a state
an agent built up over earlier tasks they fail for reasons that have nothing to do with the arm.

So every task starts from its commit's real parent, and what differs between arms is one cleanup
made just before. This measures what a separate cleanup gives the next change to the same code. It
does not measure cleanups adding up over many changes; that stays unmeasured.

## Tasks

`s1_tasks.py mine` (run in the cloud on clones with history since 2026-04-01) wrote
`s1-task-candidates.csv`, committed with this file: 168 candidates, Archon 90, firebase-tools 38,
actual 18, folia-major 22 (the reserve), each repository's in a seeded order (seed 20261222).

A candidate is a first-parent commit of the 120 days to 2026-12-13 that R5 would take as a task
(`r5_tasks.why_not`: 1 to 5 source files, tests added, no dependency, build or heavy-test files,
a real message) and that also:

- adds 60 to 200 source lines (R5 and R6's tasks had a median of about 40; a change that needs
  more of the existing code read gives a cleanup room to matter);
- modifies at least one existing source file of 200 lines or more at the base. The **targets** are
  the existing source files the commit modifies, most added lines first, at most 3;
- has **guard tests**: test files that exist at the base and that the commit modifies, or that are
  named after a target (same folder, or a `__tests__`, `test` or `tests` folder under it);
- has 3 or more **neighbours**: source files in the main target's folder that the commit does not
  touch, 50 lines or more; the 8 largest are listed.

Pool at the time of writing: median 92 source lines added, median largest target 786 lines.

**Task check (Mac mini, no agent).** In candidate order per repository, with R5's set-up for the
repository (`r5-repos.json`): the base installs; the commit's tests fail on the base with the
commit's test and support files laid over it and pass on the commit's tree (R5's check); the guard
tests pass on the base; where the repository has a type-check command it passes on the base and on
the commit's tree. Results go to `s1-task-checks.csv` (candidate, status `passed` or `failed`,
reason, seconds). Checking stops for a repository when `s1_tasks.py pick` gives it 10 tasks.

**The tasks.** `s1_tasks.py pick`: per repository the first 10 passed candidates in order, at most
2 sharing a main target; repositories in the order Archon, firebase-tools, actual, folia-major
until there are 30 tasks, so the reserve only fills what the first three leave open. Fewer than 30
is run as it is. `s1_tasks.py schedule` writes `s1-schedule.csv`: repositories one after another,
tasks in a seeded order, each task's three arms together in a seeded order.

## Arms

All arms: the repository's documents as they are (R5's "with" condition, including its CLAUDE.md
import of a root instruction file), repository settings files removed as in R5, model
`claude-sonnet-5-5`, R5's agent flags and time limit (15 minutes), up to 2 re-runs after a harness
error.

| arm | before the task | then |
|---|---|---|
| N | nothing | the task |
| C | a cleanup of the targets, in a session of its own | the task, in a new session |
| E | a cleanup of 3 neighbours, in a session of its own | the task, in a new session |

### The cleanup (C and E)

1. **State.** The base, without the commit's test files.
2. **Files.** C: the candidate's targets. E: the candidate's listed neighbours are scored by the
   local engine at the base; the 3 with the lowest score are cleaned (ties by path; a file the
   engine does not score is passed over; fewer than 3 scored files are all cleaned).
3. **Prompt.** `fixPrompt(files, "lowest")` of mergegrade-app for those files, unchanged, then R6's
   footer unchanged (`r6Footer`, with Amendment 1's last line), with the tests listed being the
   guard tests, for E together with the base test files named after the cleaned neighbours
   (`s1_tasks.py named`). Records are built as in R6: score and criteria from the local engine
   (research score, `noCache`), findings from mergegrade-analyzer run locally. The mergegrade-app
   and mergegrade-analyzer commits are those on the Mac when the smoke runs start
   (`s1-setup.json`) and do not change during the runs.
4. **What is kept.** Every change outside test and test-support files. A test file the turn edited
   is put back and counted (`cleanup_tests_edited`).
5. **When there is no cleaned state.** `fixPrompt` returns nothing: `cleanup_no_prompt`. The turn
   changes no kept file: `cleanup_empty`. The turn times out or still errors after the re-runs:
   `cleanup_error`. The listed tests or the type check fail on the cleaned state:
   `cleanup_invalid`. In all four the task is not run for that arm, nothing is run again, and the
   task leaves that arm's comparisons. The counts are reported; a cleanup that breaks the code is
   a result, not a nuisance.

### The task run (all arms)

The commit's test and test-support files are laid over the state (N: the base; C, E: the cleaned
state) and committed as the task's start. The prompt is R5's (`taskPrompt`: the commit's message,
the test paths, "make them pass without editing those files"), the same text in every arm. After
the run a laid file the agent changed is put back and counted (`tests_edited`); the commit's tests
and the type check are run.

A task run is **valid** when it finished (`ok`), its tests pass and the type check does not fail.

### Smoke runs

Before the main runs, all three arms once on a passed candidate that is not a task. Their output
is not used. A harness fault they show is fixed in the run script; if this procedure itself has
to change, the cloud writes an amendment before the main runs.

## What a run leaves

Under the data folder on the Mac mini (never committed): `s1-runs/<task>-<arm>/` with
`task-prompt.txt`, `cleanup-prompt.txt`, the agent streams, `cleanup.patch`, `task.patch` (the
task run's changes to code files other than the laid files, against the task's start),
`files/start/<path>` and `files/end/<path>` (the source files the task run changed, at the task's
start and after it; a file the run created has no start copy).

Committed: `s1-task-checks.csv`, `s1-tasks.csv`, `s1-schedule.csv`, `s1-setup.json`, the run
script, and `s1-runs.csv`, one row per task and arm:

`seq, task, arm, status` (`ok`, `timeout`, `error`, or one of the four cleanup statuses),
`cleanup_files, cleanup_cost_usd, cleanup_seconds, cleanup_turns, cleanup_added, cleanup_deleted,
cleanup_guard_ok, cleanup_typecheck_ok, cleanup_tests_edited, cleanup_score_start,
cleanup_score_after, cleanup_denied_calls, cleanup_ended_blocked` (empty for N),
`attempts, seconds, cost_usd, input_tokens, output_tokens, turns, start_tests_fail, changed_files,
added_lines, deleted_lines, tests_ok, typecheck_ok, tests_edited, failed_test_runs, denied_calls,
ended_blocked, target_score_start, target_score_after`.

- `cost_usd` is the list-price cost of the run from its stream (`runCost`, as R5 and R6).
- `failed_test_runs`: in the task run's stream, Bash calls whose command names one of the task's
  test paths or starts the repository's test command, counted while their result is an error,
  up to the first one that is not. Descriptive.
- `target_score_*`: mean engine score of the candidate's targets at the task's start and after
  the task run, in every arm. `cleanup_score_*`: mean score of the cleaned files before and after
  the cleanup.

`s1-complexity.mjs` then writes `s1-complexity.csv` from the `files` folders (H23's measure).

## Measures and verdicts (`s1_analyze.py`, written before any run)

Intervals: percentile bootstrap over tasks, 2,000 rounds, seed 20261222. "Leaving one repository
out" recomputes the number without each repository in turn.

### Cost of the next change (C against N; E against N reported the same way)

Pairs: tasks whose two task runs are both valid and priced. The number is the geometric mean of
cost with the cleanup over cost without. The cleanup's own cost is not in it; it is reported
beside it.

1. Fewer than 20 pairs: none.
2. Mean of 0.85 or less, the interval's upper end below 1, below 1 with any one repository left
   out: **"next change cheaper"**; if the arm's share of valid task runs (over tasks where both
   ran) is more than 5 points below N's: "next change cheaper, validity lower".
3. Mean of 1/0.85 or more, lower end above 1, above 1 with any one repository left out: "next
   change more expensive".
4. Otherwise: "not shown".

### The change itself, read blind (C against N, E against N)

`s1_measure.py draw` pairs the two task changes of every task where both task runs ran (`ok` or
`timeout`) and left a change. `s1-pair-prompt.md` (fixed, committed with this file) shows the
task and the two diffs, each against the state its run started from, cut at 40,000 characters a
version, and asks which change is easier to maintain. The cleanup's diff is not shown.

Three labellers read every pair: Claude Code (`claude-sonnet-5-5`, tools off, empty folder), Aside
with its model named (`claude-code/claude-opus-5-5`), and an OpenAI model through `codex`
(`gpt-5.6-terra`, effort medium, as in H25 Amendment 1). Aside sees the versions the other way
round. A pair is **decided** for a version when two or more labellers pick it, "same" when two or
more say same, otherwise split. A reply that is not the asked JSON is asked once more.

1. Fewer than 20 pairs read by two or more labellers: none.
2. "same" on half or more: "no practical difference".
3. Fewer than 15 decided pairs: none.
4. The arm in 60% or more of decided pairs, lower end above 50%, above 50% with any one repository
   left out, and the outside labeller alone above 50% on at least 10 answers that are not "same":
   **"C better"** (or "E better"); with validity more than 5 points below N's: "better at a cost".
5. The mirror for N, validity aside: "N better".
6. Otherwise: "not shown".

### Reported beside them

Valid shares; cleanup statuses, changed lines, score gain and cost; medians of turns, output
tokens, seconds, failed test runs, changed lines and cost including the cleanup, over tasks valid
on both sides; mean complexity per function of the files the task changed, end minus start, arm
minus N, with its interval; each labeller's answers; agreement in the reasons is not analysed
beforehand.

## How the results will be read

- "Next change cheaper" or "C better": the first direct evidence that a cleanup pays off in the
  work that follows it, at this task size.
- "E better": cleaning a few neighbours changes what an agent writes next to them.
- "N better" in a reading: preparing the code made the next change worse to maintain; this would
  be reported as plainly as the opposite.
- "Not shown": not evidence of no effect. With 30 tasks only a cost ratio near 0.85 or below and
  a clear majority in the reading can pass. X1 makes a cost difference unlikely beforehand.

Whatever comes out is an internal record; any public use is the owner's decision.

## Limits known beforehand

- One cleanup before one task. No accumulation.
- The agent is given the tests, so nearly every run should pass; validity is a safety condition,
  not an outcome that can improve.
- Cleaned code is written by the same model family as the agent and two of the three labellers.
  The outside labeller is one model with an unrecorded context. No person reads anything.
- The diffs of two arms sit in different surroundings; the prompt tells the labellers to judge
  the change and not its context lines, which they may not manage.
- In E nothing checks that the cleaned neighbours still behave the same beyond the listed tests
  and the type check.
- Tasks come from three or four repositories, all TypeScript or JavaScript, all with agent
  instruction files, picked because they install on the Mac mini.
- A task whose cleanup did not produce a valid state drops out of that arm. If that happens
  often, the remaining tasks are the ones that were easy to clean.

## Division of work

The cloud wrote this file, `s1_tasks.py`, `s1_measure.py`, `s1-pair-prompt.md`, `s1_analyze.py`,
`s1-complexity.mjs` and their tests, and recomputes everything from the committed data. The Mac
mini writes the run script (`s1-run.mjs`, on `r5-run.mjs` and `r6-run.mjs`) to this procedure and
commits it before the smoke runs, runs the checks, the runs and the readings, and commits data
only. It does not edit the cloud's files, does not run the analysis and reports no result.

Expected: 90 task runs, 60 cleanup turns, about 180 pair readings; about US$70 to 80 at list price
(the outside labeller has no per-call price), 4 to 5 hours on the Mac mini, which is restarted
first (swap nearly full, about 7 GB free).
