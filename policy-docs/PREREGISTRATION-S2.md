# Preregistration: S2 (MergeGrade's fix prompt against a plain cleanup instruction)

Written 2026-12-16 about 17:20 KST, before any S2 run, before the S2 run script exists and before
the export comparison of step 0 has been run on anything of S1. Approved by the project owner on
2026-12-16 16:49 KST ("설계 방안대로 S2 진행해", on the design "S2 설계 초안" with both new arms;
about US$65 at list price, stop at US$80, about 6 hours on the Mac mini).

Known when this was written:

- S1 (`results-s1.md`, `results-s1-note.md`): with the files a task edits cleaned first by
  MergeGrade's fix prompt (C), the task's change was picked over the change made with no cleanup
  (N) in 22 of 29 decided pairs (75.9%, 60.0 to 90.0); the cost of the task run was not lower
  (1.08). S1 had no arm with a plain instruction, so it cannot say whether the 22 to 7 comes from
  cleaning or from cleaning by MergeGrade's findings.
- H25 (`results-h25.md`): read on their own, cleanups by the fix prompt and by a plain instruction
  were picked alike (difference 0.0), with the reading at its ceiling.
- Size: in H25 the plain instruction changed a median of 36 to 39 lines of a file; S1's C
  cleanups changed a median of 398 lines.
- Order: S1 drew which version stands first pair by pair (18 to 12 came out), and the outside
  labeller picked the cleaned side in 6 of 12 pairs where it stood first and 14 of 18 where it
  stood second (`results-s1-posthoc.md`).

## Question

When the same files are cleaned before the same task, does the cleanup made from MergeGrade's
findings leave the next change easier to maintain than the cleanup made from a plain instruction?

| | Comparison | Role |
|---|---|---|
| C against G | fix prompt against the plain instruction | **the verdict** |
| C against GT | fix prompt against a plain instruction that asks for a thorough cleanup | beside it: is a difference the findings, or how much was cleaned |
| G against N | plain instruction against no cleanup | beside it: does a small cleanup give S1's effect |
| GT against N | thorough plain instruction against no cleanup | beside it |

One verdict, on C against G. The other three are reported by the same rule and named "beside".

## What is reused from S1

- The 30 tasks (`s1-tasks.csv`), their bases, targets, guard tests and test paths.
- Arms N and C: the rows of `s1-runs.csv` and the run folders `s1-runs/<task>-N` and
  `s1-runs/<task>-C` on the Mac mini, made on 2026-12-15. They are not run again, except in the
  day check below.
- The set-up of `s1-setup.json`: Claude Code 2.1.339, model `claude-sonnet-5-5`, mergegrade-app
  `81171d0`, mergegrade-analyzer `7b5ffd1` (the Mac's work trees pinned for S1; the production
  deploys of 2026-12-16 did not touch them), the local engine (research score, `noCache`), bun
  1.4.5 for Archon, the yarn wrapper for actual. If any of these differs when the smoke runs
  start, the Mac stops and reports before running.
- The run procedure of `PREREGISTRATION-S1.md` with Amendments 1 to 5 as `s1-run.mjs` has them at
  commit `6c33358`: the state a cleanup starts from, what of a cleanup is kept, the four cleanup
  statuses, the task run, validity, the 15-minute limit, up to 2 re-runs after a harness error.

## The new arms

| arm | before the task | then |
|---|---|---|
| G | a cleanup of the task's targets from the plain instruction, in a session of its own | the task, in a new session |
| GT | a cleanup of the task's targets from the thorough plain instruction, in a session of its own | the task, in a new session |

**Files.** The targets that C's prompt of the same task has a section for: a target whose path
starts a line of `s1-runs/<task>-C/cleanup-prompt.txt` followed by ` (`. (The fix prompt covers
every file the engine scored, so this should be every target; the Mac reports any task where it is
not.) The paths are listed one per line, in the order of `s1-tasks.csv`.

**Prompt of G** (R6's arm S, letter for letter): `S_FIRST_LINE` of `r6-lib.mjs`, an empty line,
the file paths, an empty line, `r6Footer(tests, typecheck)`:

```
Improve the code quality of the files below without changing their behaviour.
```

**Prompt of GT**: the same shape with this first paragraph, one line in the prompt, in place of
`S_FIRST_LINE`:

```
Clean up the files below thoroughly, so that the next change to them is easy to make. Restructure wherever it helps: split long functions, extract helpers or modules, rename, and remove duplication. Do not change their behaviour.
```

Neither prompt carries a score, a criterion, a finding or the name MergeGrade. The footer is the
one C had: it asks to keep every exported name and signature, lists the same tests (the task's
guard tests) and carries Amendment 1's last line.

**Everything else is C's.** The cleaned files are scored by the local engine before and after the
cleanup (`cleanup_score_start`, `cleanup_score_after`) as in C; the engine's answer is not shown
to the agent. `cleanup_no_prompt` cannot occur.

## Day check

N and C were run on 15 December; G and GT run later. Before the main runs, six tasks (two of each
repository, drawn by `s2_schedule.py` with seed 20261223: U09, U10, U13, U19, U25, U29) are run
again in S1's arms, under the arm names N2 and C2, into the S2 files. C2 makes its cleanup anew.

`s2_analyze.py day` compares the 12 rows with the same task's rows of 15 December:

- cost of the task run on this day over cost on 15 December, geometric mean over the rows valid
  and priced on both days;
- the number of rows whose validity differs between the two days (a C2 whose cleanup gave no
  cleaned state counts as not valid).

**Flagged** when the mean is outside 0.8 to 1.25 or validity differs in 2 or more rows; otherwise
**ok**. Cleanup sizes on the two days are listed beside it. The day check's rows are used for
nothing else and are read by no labeller.

The main runs go ahead either way. If the day is flagged, nothing is read until the owner has
decided whether C (and N) are run again in full on the new day; that would be an amendment.

## Runs

`s2-schedule.csv` (committed with this file, written by `s2_schedule.py`): the day block (12
rows), then the main block (60 rows): repositories one after another as in S1, tasks in a seeded
order, a task's two arms together in a seeded order.

**Smoke runs.** Before the day block, G and GT once on the passed candidate that S1's smoke runs
used. Their output is not used. They show whether the two prompts run; neither wording changes
after them. A harness fault is fixed in the run script; a change to this procedure needs an
amendment from the cloud before the day block.

**What a run leaves.** As S1, under `s2-runs/<task>-<arm>/` in the data folder (never committed),
and `s2-runs.csv` with `s1-runs.csv`'s columns, one row per task and arm (G, GT, N2, C2).
`s1-complexity.mjs`'s measure is run over the S2 folders into `s2-complexity.csv` (same columns).

**Stops.** Free disk below 4 GB (the guard is not lowered). The agent cost of S2 at list price
reaching US$80: the Mac stops at the next row boundary and reports. One heavy process at a time.

## The export comparison (step 0, and again after the runs)

mergegrade-analyzer's `keptSurface` (`src/kept.mjs` at `bc436b9`, the check shipped on
2026-12-16) compares the names a changed file exported before with what it exports after. The Mac
writes a script that runs it, unchanged, over a cleanup: base = the state the cleanup started
from, head = that state with `cleanup.patch` applied, `paths` = the source files of the patch,
`testPaths` = none. (A cleanup's kept change holds no test file: the harness puts test files back
and counts them in `cleanup_tests_edited`. So the check's test part has nothing to compare here,
and what a cleanup did to tests is read from that column.)

It writes `s2-kept.csv`, one row per cleanup that left a patch:
`set` (`s1` or `s2`), `task`, `arm`, `status` (`ok`, or `error` with the row otherwise empty),
`files` (source files with an answer), `exports_base`, `exports_same`, `exports_removed`,
`exports_changed`, `exports_unverified` (sums over the files), `removed_names`, `changed_names`,
`unverified_names` (as returned, joined with spaces, `path:name`), `not_compared` (number of
files), `ms`.

- **Step 0** (before the smoke runs, no model call): S1's cleanups, C (30) and E (29).
- **After the main runs**: S2's cleanups, G and GT (and C2).

**Hand check of step 0** (the Mac session reads the patches; no person does): up to 10 cleanups
where the check reports a removed or changed export and 10 where it reports none, each drawn with
seed 20261223 from the sorted rows. For each: is the report right for that file (a flagged export
really gone or really changed in its declared signature; no export gone or changed that the check
missed). Written to `s2-kept-handcheck.csv` (`set, task, arm, flagged, right, note`), the note in
one sentence without quoting source code.

Descriptive only; no verdict hangs on it.

## The reading (`s2_measure.py`)

After the main runs and after the day check is ok (or the owner has decided). `draw` pairs, for
each of the four comparisons, the two task changes of every task where both task runs ran (`ok` or
`timeout`) and left a change: N's and C's from the S1 folders, G's and GT's from the S2 folders.
`s1-pair-prompt.md` is used unchanged; the cleanup's diff is not shown; each version is cut at
40,000 characters.

**Order.** Within a comparison, the side shown as A to Claude Code and to the outside labeller
alternates from pair to pair, repository by repository, after a seeded shuffle of the
repository's tasks and a seeded choice of who leads. Each side is first in half of a comparison's
pairs and in half of each repository's (one more or less where the number is odd). Aside sees
every pair the other way round, as in S1. The items are shuffled.

**Labellers.** As S1: Claude Code (`claude-sonnet-5-5`, tools off, empty folder), Aside with its
model named (`claude-code/claude-opus-5-5`), an OpenAI model through `codex` (`gpt-5.6-terra`,
effort medium). A pair is decided for a version when two or more labellers pick it, "same" when
two or more say same, otherwise split. A reply that is not the asked JSON is asked once more.

About 120 pairs, 360 readings.

## Verdict (`s2_analyze.py`, written and tested before any run)

Intervals: percentile bootstrap over pairs, 2,000 rounds, seed 20261223. For a comparison of X
against Y:

1. Fewer than 20 pairs read by two or more labellers: none.
2. "same" on half or more: "no practical difference".
3. Fewer than 20 decided pairs: none.
4. X in 60% or more of decided pairs, the interval's lower end above 50%, above 50% with any one
   repository left out, and the outside labeller alone above 50% on at least 10 answers that are
   not "same": **"X better"**; where X's share of valid task runs (over tasks where both ran) is
   more than 5 points below Y's: "X better at a cost".
5. The mirror for Y.
6. Otherwise: "not shown".

(S1 asked for 15 decided pairs; the design the owner approved says 20.)

### How the size of the cleanup is read

- C against G and C against GT are also given in three groups of pairs, by how many more lines C's
  cleanup changed than the other arm's (`cleanup_added + cleanup_deleted`).
- **GT matched C's size** when GT's median cleanup size is half of C's or more, over the tasks
  where both cleanups left a state. If it did not, the report says so and C against GT is not
  read as a comparison at equal size.

### Reported beside the verdict

Rows by arm and status; cleanup statuses, changed lines, score gain and cost per arm; the export
comparison per arm; medians of turns, cost, changed lines and cost with the cleanup's own, over
tasks valid in all four arms; complexity per function of the files the task changed, arm minus N;
each labeller's answers; which side stood first.

## How the results will be read

Written down beforehand so that every outcome has a consequence for the product:

| C against G | C against GT | Reading | In the product |
|---|---|---|---|
| C better | C better (GT matched) | the findings help the next change beyond the amount cleaned | keep investing in what the prompt says; internal record that a cleanup by the findings reads better afterwards than one by a plain instruction |
| C better | not shown, or GT not matched | the difference may be how much was cleaned | consider a shorter prompt that says which file and how far; the product's part is choosing the file and checking the result |
| not shown | any | a small plain cleanup leaves the next change reading the same | make no claim for the prompt's wording; put the work into the cleanup queue and the cleanup check |
| G better | any | the fix prompt changes more than helps | a mock-up of a narrower cleanup prompt |

G against N "not shown" together with C against G "C better": a small cleanup is not enough for
S1's effect.

"Not shown" is not evidence of no difference: with 30 tasks only a share near 70% or above can
pass. Whatever comes out is an internal record; any public use is the owner's decision.

Expectation of the author before any run: C against G leans to C about as likely as not, because
of size; C against GT is not shown.

## Limits known beforehand

- N and C were run a day earlier than G and GT. The day check looks at cost and validity on six
  tasks; it cannot show that the changes themselves would read the same.
- One agent model, three repositories, 30 tasks, one cleanup before one task. No accumulation.
- No person reads anything. Two of the three labellers are of the agent's model family.
- The labellers may not separate the task's change from the structure the cleanup left; in C
  against G and C against GT both sides sit on cleaned code, which makes this smaller than in S1's
  C against N, not absent.
- GT's wording is new and is one wording. A different thorough instruction could do otherwise.
- G and GT name the files but give no reason to pick them; choosing the files is MergeGrade's in
  all three cleanup arms and is not tested here.
- A task whose cleanup left no valid state drops out of that arm's comparisons.

## Division of work

The cloud wrote this file, `s2_schedule.py`, `s2-schedule.csv`, `s2_measure.py`, `s2_analyze.py`
and `test_s2.py`, and recomputes everything from the committed data. The Mac mini writes the run
script for the new arms (on `s1-run.mjs`, into S2's own files so that no S1 file changes) and the
export-comparison script to this procedure, commits them before the smoke runs, runs step 0, the
smoke runs, the day block, the main block, the complexity and export measures and the readings,
and commits data only. It does not edit the cloud's files, does not run the analysis (the cloud
runs `s2_analyze.py day` on the pushed rows of the day block) and reports no result.

Expected: 60 cleanup turns and 60 task runs in the main block, 6 cleanup turns and 12 task runs in
the day block, about 360 readings; about US$65 at list price; about 6 hours on the Mac mini.
