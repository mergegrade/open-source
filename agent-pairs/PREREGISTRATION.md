# X1 preregistration: do coding agents change better-scored code more cheaply? (2026-12-08)

Committed before any pair is made or any trial runs. Changes after that get a dated amendment at
the end; nothing above it is edited.

## Question

The file-level observational studies (M2, M2b, M2c, X2 in `../validity-study`) could not separate
the MergeGrade score from file size and structure. X1 fixes both by design: the same repository,
the same task and the same file size, with only the code's quality changed. Does a coding agent
spend less to make the same change in the better-scored version?

Closest published design: Trivedi and Schmitt (2026), "Does Code Cleanliness Affect Coding
Agents? A Controlled Minimal-Pair Study" (arXiv 2605.20049): 6 pairs, 33 tasks, 660 runs; cleaner
code cut input tokens 7.1% and file re-reads 34%, with no change in pass rate.

## This stage: the pilot (54 runs)

The pilot checks the harness, task difficulty and run-to-run variance. **It gives no verdict.**
Its runs are not reused in the main experiment.

### Pairs

- **Repository:** mergegrade-app at commit `422449e`, as a history-free snapshot (no git history,
  so an agent cannot read the other version).
- **Clean side:** three files as they are at that commit: `src/feedback/prompt.ts` (pair A),
  `src/setup/files.ts` (B), `src/metrics/weekly-markdown.ts` (C).
- **Messy side:** made by Claude Code with the fixed instruction in `degradePrompt`
  (`1-make-pairs.mjs`): harder to read, same behaviour. Kept only if all hold:
  lines within ±10% of the clean file; comment lines within ±10%; the same exported names; the
  app's tests and type check pass; the production MergeGrade engine scores it at least 10 points
  below the clean file. Up to 3 attempts per pair; a pair that fails all 3 is left out and
  reported.
- The pilot only degrades (clean = real code). The main experiment adds pairs made in the other
  direction (improving low-scored files), so the direction of editing is not confounded.

### Tasks

Three per pair (`tasks/<id>/task.md`), each with a hidden vitest file (`hidden.test.ts`) that
tests only exported functions, so it applies to both sides unchanged. Every hidden test was
checked before this commit: it fails on the clean base and passes with a reference change
(`reference.patch`), with `tsc` passing. B3 is a one-line change and doubles as a calibration
task (little to read on either side).

### Runs

- 3 pairs × 3 tasks × 2 sides × 3 repetitions = 54 runs, in the seeded order of
  `schedule()` (seed 20261208), on one Mac, one at a time.
- Agent: Claude Code headless (`claude -p`), model `claude-sonnet-5-5`, flags in `CLAUDE_FLAGS`
  (`harness.mjs`): edits allowed, Bash limited to tests and the type checker, project settings
  only, no MCP servers, no saved sessions. Prompt: the task text plus "When you are done,
  `npm test` and `npm run typecheck` must pass." 15-minute limit.
- Billed to the user's Claude Code subscription, not the API.

### Measures (per run)

- **Primary for the main experiment: input tokens** (input + cache creation + cache read, from
  the run's result line).
- Secondary: output tokens, turns, file reads, re-reads of a file already read (`revisits`),
  edit calls, lines edited (git diff, hidden test excluded), wall time.
- Pass: the hidden test and the type check pass after the run. The full suite is recorded
  separately (some tasks change behaviour an existing test pins).
- Harness error: the CLI exits non-zero, times out or writes no result line.

### Pilot report (`3-analyze.mjs`)

Messy/clean ratio of each measure's geometric mean, averaged over tasks with a 95% t-interval;
the within-cell SD of the log measure; pass counts per task and side.

### Gates to the main experiment

- Harness errors under 10% of runs.
- No task that no run passed on either side (such a task is replaced before the main run).

## Main experiment (fixed now, sized after the pilot)

- 8 pairs from at least 4 repositories (both directions), 4 tasks each, 5 repetitions per side
  (≈320 runs), unless the pilot's within-cell SD says more repetitions are needed for a 95% CI
  half-width of 5% on the input-token ratio; then the number is set in an amendment before any
  main run.
- Model: mixed effects on log input tokens with side as the fixed effect and task as a random
  effect. Ratio messy/clean (or clean/messy) with a 95% CI.
- **Decision rule (input tokens, clean over messy):** ratio ≤ 0.95 with upper bound < 1 →
  "agents spend less on better-scored code"; upper bound ≤ 1.02 and lower bound ≥ 0.95 → "no
  meaningful effect"; otherwise inconclusive. Reported whatever it shows, with pass rates beside it.
