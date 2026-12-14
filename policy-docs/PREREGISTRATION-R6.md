# Preregistration: R6 (written rules against feedback after the fact)

Written 2026-12-15 00:0x KST, before any second-turn run, before any pair is read and before the
run script exists. Follow-up to R5 (`PREREGISTRATION-R5.md`, `results-stage4.md`). Approved by the
project owner on 2026-12-14 23:50 KST (decision card: "30과제·조건 3개(90회)").

Known when this was written: R5's results (confirmed rule violations 4 with the rules and 7
without, tests 30/30 in both, MergeGrade score 66.9 against 66.8) and W4's (`results-h15.md`,
`results-h16-amendment.md`: the product's fix prompt raised the score more often than a generic
instruction, 75.0% against 36.7%, and was not shown to restructure more). Nobody has compared any
two versions of an R5 task side by side, and no R5 end state has been given a second turn.

## Question

Which makes an agent's change easier to maintain: rules written in the repository's documents
before the work, or feedback on the change after it? And does feedback still add something where
the rules are already written?

R5 and W4 cannot answer this together: their tasks and their measures differ, and W4's measure is
the score the feedback is built from. Here the same tasks are finished under every arm and the
versions are compared by readers who are told nothing about the arms.

## Arms

All arms use R5's 30 tasks (`r5-tasks.csv`), R5's start states and R5's two document versions.

| arm | documents | first run | second turn |
|---|---|---|---|
| N | rules deleted | R5 "without" run, reused | none |
| R | as they are | R5 "with" run, reused | none |
| F | rules deleted | R5 "without" run | the product's fix prompt, once |
| S | rules deleted | R5 "without" run | a generic instruction, once |
| RF | as they are | R5 "with" run | the product's fix prompt, once |

New runs: 30 tasks × (F, S, RF) = 90 second turns. N and R are not run again.

### Start state of a second turn

R5's start state for the task and condition (the base, the commit's test and test-support files
laid over it, that condition's documents) with the first run's `diff.patch` applied, committed as
the new start state. `diff.patch` holds code files only, so prose the first run edited (a
changelog entry in 12 of the 60 runs) is not carried over; the same holds for every arm. Before the
second turn the task's tests are run on this state (`start_tests_ok`). R5 recorded all 60 as
passing; a state that does not pass is a harness problem to fix before the main runs, and a task
whose state cannot be made to pass is dropped from every comparison and reported.

### Target files

The non-test source files the first run changed, at most 3, most added lines first, ties by path
(R5's `scoredPaths`, the files R5 scored). A first run with no such file gets no second turn
(status `no_target`); the arm's version is then the first run's version.

### Second-turn prompts

- **F and RF:** the text `fixPrompt(files, "lowest")` of mergegrade-app returns for the target
  files, unchanged, then the footer. The record of each file is built as in W4 Amendment 1: score
  and criteria from the local engine (`/internal/score-file`, research score, `noCache`), analyzer
  findings from mergegrade-analyzer run locally on the start state. The mergegrade-app and
  mergegrade-analyzer commits are the ones on the Mac when the smoke runs start and are recorded
  in `r6-setup.json`; they do not change during the runs. Where `fixPrompt` returns nothing, there
  is no second turn (status `no_prompt`) and the arm's version is the first run's version.
- **S:** `Improve the code quality of the files below without changing their behaviour.` then the
  target paths, one per line, then the footer. This is W4's generic instruction with the same
  files.
- **Footer (all three):**

  ```
  Keep every exported name and signature of these files. Change other files only as far as this
  change needs it.
  The tests that cover this code are:
  <the task's test file paths, one per line>
  They must still pass and you must not edit them.<" The type check must still pass." when the repository has one>
  Do not commit. Stop when you are done.
  ```

- The second turn is a new session: it does not see the first run's conversation or the task
  text, as an agent that picks up a review comment would not. The prompts of the three arms differ
  only in their first part.

### Runs

- R5's run frame and settings (`r5-run.mjs`): Claude Code headless, `claude-sonnet-5-5`, project
  settings only (the outside repository's own `.claude/settings*.json` dropped), no MCP servers,
  tools Read, Edit, Write, Glob, Grep and the repository's Bash allowance (its test and type-check
  commands, `r5-repos.json`), 15 minutes, dependencies linked from an install of the base.
- Order: `r6-schedule.csv` (`r6_measure.py schedule`, seed 20261218). Repositories come one after
  another and a task's three runs stay together, so that one install is on disk at a time; the
  order of repositories, tasks and arms is seeded.
- A run that ends on a harness error is run again, at most twice. A run stopped at 15 minutes is
  kept as `timeout` and measured as it stands.
- Two smoke runs come first, an F and an S turn on the end state of R5's smoke candidate (not a
  task; its first run is repeated if its end state is gone). Problems found there are fixed before
  the first main run and listed in the results. Any change after the first main run is an
  amendment.

### What a second turn leaves

- The laid-over test files are restored to the commit's version (`tests_edited` = 1 when the turn
  had changed one), then `tests_ok` and `typecheck_ok` as in R5.
- `r6-runs/<task>-<arm>/diff.patch`: the whole change against R5's start state (first run plus
  second turn) in code files, without the laid-over files, made the way R5 made its `diff.patch`.
  With `no_target` or `no_prompt` it is a copy of the first run's. `turn.patch`: the second turn
  alone. Both stay on the Mac.
- `r6-runs.csv`: task, arm, seq, status (ok, timeout, error, no_target, no_prompt), attempts,
  seconds, cost_usd, input_tokens, output_tokens, turns (all of the second turn), target_files,
  start_tests_ok, changed_files, added_lines, deleted_lines (whole change), turn_added,
  turn_deleted, tests_ok, typecheck_ok, tests_edited, score_start, score_after (mean research score
  of the target files before and after the turn; a target the turn deleted is left out of the
  after mean).
- `r6-pr-rule.csv` (one row per task and R5 condition, from the scores above plus the base's
  scores of the target files): task, condition, target_files, new_files, dropped_files (1 point or
  more below the base), prompt (1 when `fixPrompt(files, "pr")` with no gate returns a prompt).
  This counts how often the product as shipped would have said anything about these changes.

## Measures

### Primary: blind comparison of two versions

- Comparisons, each over the tasks where both versions exist:
  - **FR**: F against R, feedback against rules. **This is the experiment's verdict.**
  - **FS**: F against S, the product's feedback against a generic second pass.
  - **RFR**: RF against R, feedback added to rules.
  - **RN**: R against N, R5 read with this measure (reference).
- A pair is the two versions' whole diffs against the same start state. The reader gets the frozen
  instructions (`r6-pair-prompt.md`), the task as the first run's prompt stated it, and the two
  diffs as A and B, each cut at 30,000 characters; nothing about arms, documents or scores. The
  question: which version leaves the code easier to maintain, or "same".
- Two labellers read every pair, one pair per call: Claude Code headless (`claude-sonnet-5-5`,
  tools off) and Aside (`aside exec --agent claude-code`). Which version is A is drawn per pair
  (`r6_measure.py draw`, seed 20261218), and Aside sees the two the other way round from Claude
  Code, so that a liking for a position makes them disagree instead of agree. Reading order is
  seeded. A reply that does not parse is asked once more. Two byte-identical diffs are recorded as
  "same" without a call.
- Per pair: **decided** when both labellers name the same version, **same** when both say same,
  **split** otherwise. A pair is readable when both labellers gave an answer.

### Guard

A version is **valid** when the task's tests pass on the restored test files and the type check
passes where the repository has one.

### Secondary (descriptive, no verdict)

- Confirmed rule violations per arm: the 90 new diffs are read against the task's rule list with
  R5's prompt, rule lists and two labellers (`r6_measure.py rules`); N and R keep R5's readings.
- MergeGrade research score of the target files per arm, and `score_after − score_start`.
- Added and deleted lines of the whole change, list price and seconds (first run plus second
  turn), second turns that edited a test file.
- The pull-request rule count (`r6-pr-rule.csv`).
- Labellers' agreement on pairs (same answer, kappa), and results by repository.

## Analysis and verdict (`r6_analyze.py`)

For a comparison of arm X against arm Y:

- Win share = pairs decided for X / decided pairs. Interval: percentile bootstrap over tasks, 2,000
  resamples, seed 20261218. Leave-one-out: the share with each repository dropped in turn.
- Guard: share of valid versions, X minus Y, over the tasks with both versions.
- Verdict, in this order:
  - **none** with fewer than 20 readable pairs;
  - **no practical difference** when both labellers say "same" on half or more of the readable pairs;
  - **none** with fewer than 15 decided pairs;
  - **X better** when the win share is 60% or more, the interval's lower bound is above 50%, the
    share stays above 50% whichever repository is left out, and X's valid share is not more than
    5 points below Y's; **X better at a cost** when only the guard fails;
  - **Y better** / **Y better at a cost** by the same rule mirrored (40% or less, upper bound
    below 50%, below 50% with any repository left out, guard on Y);
  - **not shown** otherwise.
- The experiment's verdict is FR's. FS and RFR get their own verdicts by the same rule and are
  reported as such; no correction is made for reading three comparisons, which is why only FR
  carries the experiment's name. RN is a reference.

## Cost and time

Second turns: 90 runs, expected list price US$20 to 25 and about 2 hours with installs. Reading:
120 pairs and 90 diffs, each by two labellers (420 calls), about 25 minutes, list price about US$6
to 10; every call's time and Claude Code list price is logged (`r6-label-calls.csv`). Engine under
US$1 (cap US$1.50). Agent runs and labelling use the Claude Code subscription on the Mac.

## Limits known in advance

- Thirty tasks in six repositories. With about 20 decided pairs only a win share near 75% or more
  can clear the bar; a smaller true difference will come out "not shown" or "none".
- The readers, the agent and the model behind the fix prompt are Claude models. Readers may like
  what the fix prompt asks for, which would favour F and RF. The MergeGrade score is kept out of
  the verdict for this reason, but the readers' taste is not independent of it. FS and the
  position swap bound this only partly; a human reading of a sample is not part of this
  registration.
- F, S and RF have had two turns and N and R one. FS separates the content of the feedback from
  the second look; cost is reported per arm.
- The fix prompt points at the lowest criteria of the whole target file, so F and RF also change
  code the task did not touch, and their diffs are longer. A longer diff can read as more work to
  review; the instructions ask for the resulting code to be judged, and line counts are reported.
- The second turn does not know the task. An agent in a pull request usually does.
- Validity is tests and type check; it does not check that exported names stayed the same, which
  W4 found the fix prompt sometimes breaks by adding exports.
- R5's first runs are reused. Their rule violations and scores were known before this was written;
  their side-by-side comparison was not.
- Tasks are small changes with their tests given (20 to 200 added source lines). Nothing here
  speaks for large changes or new files.

## Who does what, and what is not committed

- Cloud (this commit): this file, `r6_measure.py`, `r6-pair-prompt.md`, `r6_analyze.py`,
  `test_r6.py`, `r6-schedule.csv`.
- Mac mini: the run script (`r6-run.mjs`, building on `r5-run.mjs` and W4's prompt builder,
  committed before the smoke runs), `r6-setup.json`, the runs, `r6-runs.csv`, `r6-pr-rule.csv`,
  then `r6_measure.py draw`, `pairs`, `rules`. The Mac does not edit the cloud's scripts; a needed
  fix is reported, made as its own commit and listed in the results.
- The cloud runs `r6_analyze.py` on the committed files and writes the results.
- Not committed: diffs, prompts (they hold code and commit messages), agent streams, labeller
  prompts and raw answers. Labellers' one-sentence reasons and evidence lines (at most 160
  characters) are committed.
- Every result is reported whatever the verdict and stays in this repository unless the owner
  decides otherwise.

## Amendment 1 (2026-12-15 00:4x KST, after the two smoke runs, before any main run)

What the smoke runs showed (candidate 10-06, not a task; both turns ok, tests and type check
passing): the F turn wrote a new helper module and then tried to rewrite the target with a
`python3` script. That command is outside the repository's Bash allowance, the headless run denied
it, and the agent ended its turn asking for approval, leaving an unused new file and the targets
unchanged. R5's first runs met the same denials (57 of 60 runs had at least one) and went on with
the Edit tool. A turn that stops to wait for an approval nobody can give is an effect of running
unattended, not of the feedback, and the long fix prompt may meet it more often than the generic
instruction. As registered ("Problems found there are fixed before the first main run"), it is
fixed here.

- **Footer, all three arms.** One sentence is added as the footer's last line, after "Do not
  commit. Stop when you are done.":

  ```
  This run is unattended: nobody can approve anything. Edit files with the Edit and Write tools; the only commands you can run are the test and type-check commands.
  ```

  The tools and the Bash allowance do not change. The three prompts still differ only in their
  first part.
- **Recorded per second turn** (`r6-runs.csv`, two more columns): `denied_calls`, the number of
  tool calls the run denied, and `ended_blocked`, 1 when the turn's last tool call was denied (the
  agent stopped there). A turn that ends blocked is still that arm's version and is not run again.
- **Reported, secondary, no verdict:** turns that ended blocked per arm, and each comparison's win
  share without the pairs that hold such a turn.
- The smoke runs are repeated with the new footer before the main runs; their data stays outside
  the repository as before. Nothing else changes. No main run and no reading existed when this was
  written.
