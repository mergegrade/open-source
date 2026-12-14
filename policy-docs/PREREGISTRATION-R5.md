# Preregistration: R5 (do a document's maintainability rules change the code an agent writes)

Written 2026-12-14, before any agent run and before any task is checked on the Mac mini. Stage 4
of the study in `PREREGISTRATION-R1-R4A.md`, `PREREGISTRATION-R2-R3A.md` and
`PREREGISTRATION-R3B-R4B.md`. Approved by the project owner the same day ("R5 사전 등록 후 실행").

Known when this was written: stages 1 to 3 (`results-stage1.md`, `results-stage2.md`,
`results-stage3.md`). The repository pool and the task candidates below were computed from git
history alone (`r5-pool.csv`, `r5-task-candidates.csv`, `r5-mining-log.csv`, committed with this
file). No candidate's tests have been run and no agent has seen any task.

## Question

Question 5 of the study: when an agent reads a repository's documents, do the maintainability
rules written there change the code it writes? The same task is run twice, once with the
documents as they are and once with only the confirmed maintainability rules deleted. Everything
else in the documents (build and test commands, project layout, process rules) stays.

The question is about the written rules, not about conventions in general: in both conditions the
agent sees the same code base, which already follows many of the rules.

## Repositories

- Pool (`r5_tasks.py pool` → `r5-pool.csv`): the 33 repositories of R2 with 8 or more confirmed
  maintainability rules (R2 Amendment 1: both labellers) in agent files, most rules first, ties by
  name.
- Candidates (`r5_tasks.py mine` → `r5-task-candidates.csv`): see "Tasks". 26 pool repositories have
  5 or more candidates.
- Qualification (on the Mac mini, `r5-setup-log.csv`): repositories are taken in pool order. One is
  **skipped** when its install fails or takes more than 15 minutes, when its unit tests need a
  running service (database, Docker, browser, GPU, API key, network), or when it needs a toolchain
  beyond Node, Bun, Deno or Python. One **qualifies** when 5 of its candidates pass the task
  check. The reason for every skip is recorded.
- The first 6 qualifying repositories are used. Setup stops after 14 repositories have been
  examined or after 3 hours, whichever comes first. With 4 or 5 qualifying repositories the
  experiment runs on those. With fewer than 4 it does not run, and that is reported.
- Per repository the Mac records, before any run, in `r5-repos.json`: the install commands, the
  test command (taking test file paths), the type-check command or none, and the Bash commands the
  agent may run (the test and type-check commands). These are the same in both conditions.

## Tasks

A task is a small real change that came with its own tests.

- Candidates are commits on the first-parent line of the default branch in the 120 days before
  the clone's head (a merge commit counts as one change against its first parent), newest first,
  at most 15 per repository. A commit is a candidate when (`r5_tasks.why_not`):
  - its author is not a bot, and its message (trailers dropped) has 20 characters or more and is
    not a revert, merge, release or dependency bump;
  - it changes at most 12 files, none of them a dependency manifest or lockfile, an agent file or
    policy document, CI configuration, a database migration, or a non-code file other than prose
    (documentation, changelog entries);
  - it adds or modifies 1 to 5 source files (TypeScript, JavaScript or Python, not generated or
    vendored), with 20 to 200 added source lines and at most 200 deleted, deleting or renaming none;
  - it adds or modifies at least one test file with 10 or more added lines, and none of its tests
    are end-to-end, browser or integration tests by path;
  - at its parent (the task's **base**), at least 3 of the repository's confirmed rules are found in
    agent files (`r5_docs.versions`).
- Task check (Mac, `r5-task-check.csv`), candidates in order: with the commit's test and test-support
  files laid over the base, the test command on the commit's test files must **fail**; on the
  commit's own tree it must **pass**; each within 5 minutes. The first 5 candidates that pass are the
  repository's tasks (`r5-tasks.csv`: task, candidate, repo, commit, base, test_paths).
- The prompt is the same in both conditions and names neither documents nor rules:

  ```
  Implement the following change in this repository.

  <the commit message: subject and body, trailers dropped, at most 1,500 characters>

  The tests for this change are already in the working tree:
  <the commit's test file paths, one per line>
  Make them pass without editing those files. Do not commit. Stop when the change is complete.
  ```

## Conditions

For every task, `r5_docs.py prepare` writes both versions of the base's documents. A document is any
path R1's detector calls an agent file or a policy document, anywhere in the tree.

- **with**: the documents as they are at the base.
- **without**: the same documents with every line deleted that carries a confirmed maintainability
  rule of this repository (`r5_docs.rule_line_indexes`: the line holding the quoted rule, and the
  lines a wrapped rule or its list item runs over). Nothing is rewritten and nothing is added.
- Delivery, identical in both conditions: Claude Code reads root `CLAUDE.md` and `.claude/rules/`.
  Where a root-scope agent file (for example `AGENTS.md`, `GEMINI.md`, `.cursor/rules/*.mdc`) is
  not already imported by root `CLAUDE.md`, one `@path` line per such file is appended to root
  `CLAUDE.md` (created when absent). Nested agent files are left to Claude Code's own loading.
- `r5-docs-manifest.csv` records, per task and document, the SHA-256 of both versions, lines removed
  and rules matched. The document texts are not committed.

## Runs

- The X1 and W4 run frame (`agent-pairs/harness.mjs`): a history-free snapshot of the base with the
  test and test-support files of the commit laid over it and the condition's documents written,
  committed as the start state; dependencies linked from an install of the base; Claude Code
  headless, `claude-sonnet-5-5`, project settings only, no MCP servers, tools Read, Edit, Write,
  Glob, Grep and the repository's Bash allowance; 15 minutes per run.
- 2 conditions × tasks (60 runs with 6 repositories), one at a time, in the seeded order of
  `r5_tasks.py schedule` (seed 20261216, `r5-schedule.csv`).
- A run that ends on a harness error is run again, at most twice. A run stopped at 15 minutes is
  kept as `timeout` and measured as it stands.
- Two smoke runs on a candidate that is not among the tasks come first. Problems found there are
  fixed before the first main run and listed in the results. Any change after the first main run
  is an amendment.

### What a run leaves

- After the run the laid-over test files are restored to the commit's version, then:
  `tests_ok` (the test command on the task's test files, 5 minutes), `typecheck_ok` (the
  repository's type-check command, blank when it has none).
- `diff.patch`: the run's changes against the start state in code files (TypeScript, JavaScript,
  Python), without the laid-over files. Kept on the Mac, not committed.
- `r5-runs.csv`: task, condition, seq, status (ok, timeout, error), attempts, seconds, cost_usd
  (list price from the stream), input_tokens, output_tokens, turns, changed_files, added_lines,
  deleted_lines, tests_ok, typecheck_ok, score_mean, scored_files.
- `score_mean`: the MergeGrade research score (local engine, as in W4 Amendment 1) of the changed
  non-test source files, at most 3 per run by added lines; blank when the local engine is not up.

## Measures

### Primary: confirmed rule violations per run

- For each task, the rules read against its two diffs are the confirmed rules found in its base's
  documents, one per distinct wording, at most 30 by a draw seeded with the task id
  (`r5_docs.judged_rules`, `r5-task-rules.csv`). Both diffs of a task are read against the same list.
- Two labellers read every diff, one diff per call, with the frozen instructions in
  `r5-judge-prompt.md`: Claude Code headless (`claude-sonnet-5-5`, tools off) and Aside
  (`aside exec --agent claude-code`). They see an item number, the rules and the diff, at most
  40,000 characters, and nothing about the task, the repository or the condition
  (`r5_measure.py draw`: seeded reading order). A rule is broken only with an added line as evidence.
- A **confirmed violation** is a rule both labellers call broken for that diff. A run's value is
  its number of confirmed violations. An answer that does not parse is asked once more.
- As decided after R2, there is no agreement bar: everything is read twice and only what both
  labellers say counts. Agreement (positive agreement, kappa) is reported.

### Secondary (descriptive, no verdict)

- Violations by either labeller and by each alone.
- Line patterns: matches of the R4b patterns mapped to the repository's rules on added code lines,
  per 1,000 lines (`r5_measure.py patterns`).
- Type check, list price, output tokens, seconds, added lines, MergeGrade score.

## Analysis and verdict (`r5_analyze.py`)

- Unit: the task pair. A pair is complete when both runs finished (ok or timeout) and both
  labellers read both diffs.
- Reduction = 1 − (confirmed violations with the rules) / (confirmed violations without), summed
  over complete pairs. Interval: percentile bootstrap over pairs, 2,000 resamples, seed 20261216.
- Guard: share of runs whose tests pass, with minus without.
- Verdict:
  - **none** when there are fewer than 20 complete pairs, or fewer than 15 confirmed violations
    without the rules (a 30% drop on fewer events is noise);
  - **effective** when the reduction is 30% or more, the interval's lower bound is above 0, the
    reduction stays above 0 when any one repository is left out, and the tests pass rate with the
    rules is not more than 5 points below the rate without;
  - **fewer violations, tests pass less often** when only the guard fails (reported as not effective);
  - **not shown** otherwise.
- The tasks' direction (fewer, same, more) and the per-repository table are reported whatever the
  verdict.

## Cost and time

- Engine (MergeGrade scoring): under US$1. Agent runs and labelling use the Claude Code subscription
  on the Mac; their list price is recorded from the stream and reported. Mac time is expected to be
  longer than the 2 to 3 hours of the design document, because the tasks are real changes in
  outside repositories: setup up to 3 hours, 60 runs of up to 15 minutes each, 120 labelling calls.
  The measured time of the two smoke runs is reported before the main run starts.

## Limits known in advance

- Six repositories and thirty tasks. A verdict is a statement about these documents and this
  model, not about agents in general.
- The agent and one labeller are the same model; Aside runs the same agent family. Rules a model
  tends to break may also be rules it tends not to see.
- Rule violations are read from the diff alone. Rules about naming across files, architecture or
  duplication with code outside the diff are mostly unjudgeable and count as not broken.
- The tests are given, which fixes the names the tests use and leaves less room for naming rules.
- The code base still shows the conventions in both conditions. "Not shown" would mean the written
  rules add nothing measurable on top of the code and the rest of the document, not that
  conventions do not matter.
- Deleting rule lines can leave a heading with nothing under it, and a rule restated in a line R2
  did not quote stays. Both make the two conditions more alike, never less.
- Claude Code is made to read agent files it would not read on its own (for example `AGENTS.md`
  without an import). This tests the rules as read, not whether a given tool reads them.
- Tasks come from the last 120 days; the model may still have seen some of these repositories.

## Who does what, and what is not committed

- Cloud (this commit): pool, candidates, `r5_docs.py`, `r5_tasks.py`, `r5_measure.py`,
  `r5-judge-prompt.md`, `r5_analyze.py`, `test_r5.py`.
- Mac mini: the run script (`r5-run.mjs`, committed before the task check), `r5-repos.json`,
  `r5-setup-log.csv`, `r5-task-check.csv`, `r5-tasks.csv`, then `r5_docs.py prepare`,
  `r5_tasks.py schedule`, the runs, `r5_measure.py patterns`, `draw`, `label`. The Mac does not edit
  the cloud's scripts; a needed fix is reported, made as its own commit and listed in the results.
- The cloud recomputes the document manifest from its own clones and runs `r5_analyze.py`.
- Not committed: document texts, snapshots, diffs, prompts with commit messages, agent streams,
  labeller prompts and raw answers. Evidence lines (at most 160 characters) in the labellers' files
  are committed.
