# X1c preregistration: do agents change fewer lines in better-scored code? Real pairs only (2026-12-09)

Committed before any candidate is mined, scored or run. Changes after this commit get a dated
amendment at the end; nothing above it is edited.

## Why this follows X1

X1 (480 runs, `results-main.md`, commit acac3a0) found no difference in its primary measure,
input tokens (clean/messy 1.014, 95% CI 0.976–1.053). A secondary measure moved: lines edited,
0.841 (0.798–0.886); in the edit-call breakdown (`edit-breakdown.md`, 2fdd78d) source lines
0.83. That effect sat almost entirely in the **degrade** pairs (0.73), where the messy side was
written by Claude Code, and not in the **refactor** pairs (1.01), where the clean side was
written by Claude Code. On the messy side agents also edited files outside the task about 3 times
as often. Both sides of every X1 pair had one version written by Claude Code, so the 16% could be
a property of how Claude Code degrades code rather than of the MergeGrade score.

X1c asks the same question with **no generated code at all: both versions of every pair are
real commits written by the projects' own developers.**

Question: when a coding agent makes the same change in the better-scored and the worse-scored
real version of a file of the same size, does it change fewer source lines in the better-scored
one, without passing less often?

## Pairs: real before/after versions of one file

Source repositories: the TypeScript/JavaScript repositories of the X2 list (28 repositories in
`../validity-study`): TanStack/query, eslint/eslint, excalidraw/excalidraw, facebook/react,
honojs/hono, mui/material-ui, n8n-io/n8n, nestjs/nest, prisma/prisma, remix-run/react-router,
storybookjs/storybook, sveltejs/svelte, trpc/trpc, vercel/next.js, vitejs/vite,
vitest-dev/vitest, vuejs/core, withastro/astro.

A **candidate** is a first-parent commit on the default branch between 2023-06-01 and
2026-11-28 and one file `F` it changes, where all of these hold (`x1c-mine.mjs`):

1. `F` is a `.ts`, `.tsx`, `.js`, `.mjs` or `.cjs` source file, not a test, story, fixture,
   declaration (`.d.ts`), generated, vendored or example file.
2. The commit changes no other non-test source file (tests, docs and changelogs may change).
3. `F` has 120–450 lines before and after, and the line counts differ by at most 10%.
4. At least 25% of `F`'s lines are added or deleted (`git diff --numstat`, added + deleted ≥
   0.25 × lines before): a real rewrite, not a one-line fix.
5. `F` exports the same names before and after.

The mined list is written in full to `x1c-candidates.csv` before any candidate is scored.

**Scoring.** Each candidate's two versions are scored with the production engine
(`/internal/score-file`, the same call as X1), in the order of a seeded shuffle of the candidate
list (seed 20261209), until enough pairs are kept or the list runs out. Scores are written to
`x1c-scores.csv` as they come in, kept pairs or not.

**A pair is kept** if all hold, checked in that shuffled order:

6. The two versions' scores differ by at least 10 points. **Clean** = the higher-scored version,
   **messy** = the lower, whichever of before/after it is. (The direction of the commit, improving
   or worsening, is recorded and reported; it is not chosen.)
7. Comment lines of the two versions differ by at most 10%, or by at most 5 lines.
8. The snapshot works with both versions: the repository at the commit (after state), with `F`
   set to either version, passes the package's existing tests for `F` and its type check
   (the commands are fixed per repository in `x1c.mjs` before any trial and must take under
   3 minutes). If the commit changed tests that the before version fails, the pair is dropped.
9. At most 3 pairs per repository, and at most one pair per file path.

**Target: 12 pairs from at least 4 repositories.** If fewer than 8 pairs are found, the
experiment stops here and that is reported; no other pairs are made, and no generated code is
used to fill the gap. Between 8 and 11 pairs, the experiment runs with what was found and the
number of repetitions is not raised.

## Tasks and runs (as X1 Amendment 1)

- 4 tasks per pair, written to the same rules as X1 (`4-check-tasks.mjs`): a hidden test on
  exported behaviour only; on both sides it fails at the base and passes with that side's
  reference change; the reference changes only `F` and at least 15 lines in at least 2
  functions; `task.md` names no non-exported function. Calibration: one clean-side run per
  task; a task finished in fewer than 3 turns is replaced once.
- 5 repetitions per side per task: 12 × 4 × 2 × 5 = **480 runs** (fewer if fewer pairs), in a
  seeded order (seed 20261209), one at a time, on the Mac mini.
- Agent, model, flags, prompt, 15-minute limit, snapshot without history, harness-error re-runs
  (at most 2): unchanged from X1 (`harness.mjs`, `6-main.mjs`). Model `claude-sonnet-5-5`.

## Measures

- **Primary: source lines changed** = lines added + deleted in the trial's final
  `git diff --numstat` against the snapshot, leaving out the hidden test and every test file
  (path has a `test`, `tests` or `__tests__` folder, or ends in `.test.*` / `.spec.*`).
- Secondary: lines changed in `F` only; lines changed in other source files (out-of-task
  edits); all lines changed (X1's `editedLines`); input tokens; output tokens; turns; reads;
  re-reads; wall time.
- Pass: hidden test and type check pass after the run (as X1). The full suite is recorded.

## Analysis (`x1c-analyze.mjs`)

Model as X1's primary: `log(1 + sourceLines) ~ clean + (1 | task)`, REML, 95% CI with t on
(tasks − 1) df; the ratio clean/messy is `exp` of the side effect. Sensitivity (reported, not the
verdict): random side slope per task; leave-one-pair-out estimates; commit direction
(improving vs worsening) split.

**Verdict on the primary measure:**

- **Fewer lines in better-scored code:** ratio ≤ 0.90 and upper CI bound < 1.
- **No meaningful difference:** the whole 95% CI inside 0.93–1.07.
- **More lines in better-scored code:** ratio ≥ 1.10 and lower CI bound > 1.
- Otherwise **inconclusive**.

**Pass-rate guard:** if the clean side passes fewer runs than the messy side by more than 2
percentage points, a "fewer lines" verdict is reported as "fewer lines but lower pass rate" and is
not stated as a benefit.

**What we will say in public (fixed now).** Only on a "fewer lines" verdict that also passes the
pass-rate guard, and with every leave-one-pair-out estimate below 1, we may say: "In N real
before/after pairs from M open-source repositories, Claude Code changed X% fewer source lines in
the better-scored version for the same task, with the same pass rate." Any other verdict is
published with the same method and data, and the X1 secondary figure (0.841) is not used on its
own in public.

## Known limits, fixed now

- One agent and one model (Claude Code, Sonnet 5.5).
- Real pairs come from commits that rewrote a file; files that are rewritten may differ from
  files that never are.
- Fewer changed lines is a measure of change size, not of correctness or long-term cost.

## Amendment 1 (2026-12-09, before any mining)

Rule 1's "not a source file" is applied by the regular expression `NOT_SOURCE` in
`x1c-mine.mjs` (committed with this amendment). Besides tests, stories, fixtures, declarations,
generated (`dist`, `build`, `generated`, `compiled`), vendored and example code, it also leaves out
`scripts`, `bench`/`benchmarks` and `e2e` folders: build scripts, benchmarks and end-to-end
harnesses have no unit tests a hidden test could sit beside. Exported names are compared with
X1's `exportedNames` (declarations starting with `export`; `export { … }` lists are not read). The
miner also skips commits whose file changed fewer than 30 lines (rule 4 needs at least 30 at 120
lines) and rename entries.
