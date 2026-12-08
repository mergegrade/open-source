# X2 preregistration: do better-scored files make later changes narrower? (2026-12-08)

Written and committed before any X2 data is collected. A change to anything below after
collection starts gets a dated amendment at the end of this file; nothing is edited in place.

## Question

M2, M2b and M2c found that a MergeGrade score adds nothing to file size and prior activity for
predicting defect fixes or pull-request cost (time to merge, discussion, commits). Those outcomes
measure bugs and process. X2 asks about maintainability itself: **when someone changes a file
later, does the change stay local?** A maintainable file can be changed without touching many
others (Chowdhury et al. 2022 use diff size and revisions as maintenance-effort proxies; change
scattering is the classic cost of poor modularity).

This is stage 1 of X2 (between files, no new grading). Stage 2 (the same file graded at two
dates, file fixed effects) runs only if the user decides so after stage 1.

## Data

- **Files:** the 1,610 files of M2 (`scores.csv`), graded at each repository's commit near
  2026-06-01 (`commits.csv`), with their score, lines, prior-90-day commits (`prior.csv`) and
  lookback flag (`lookback.csv`). No new grading, no LLM calls, no cost.
- **Window:** first-parent commits on the graded branch after the graded commit and up to
  2026-11-28 (180 days after 2026-06-01), read from local clones (`git log --first-parent
  --diff-merges=first-parent --no-renames --numstat`). A merge commit counts as one change with
  its first-parent diff, so a merged pull request is one change whether squashed or not.
- **Change event:** one commit × one graded file it touched (the graded path, as it was named at
  grading; a later rename ends the file's history).
- **Exclusions (fixed now):** authors whose name or email contains `[bot]`, `dependabot` or
  `renovate`; commits that change more than 100 files (mass renames, formatting, vendoring);
  events whose numstat for the graded file is binary.

## Outcomes

- **Primary: change breadth.** The number of other source files changed in the same commit,
  analysed as log(1 + n). Source files are `.js .jsx .ts .tsx .mjs .cjs .mts .cts .py .vue
  .svelte`, excluding tests (`test/`, `tests/`, `__tests__/`, `spec/`, `e2e/`, `fixtures/`,
  `*.test.*`, `*.spec.*`, `test_*.py`, `*_test.py`), type declarations (`.d.ts`), minified files
  and build or vendored folders (`dist/`, `build/`, `vendor/`, `node_modules/`, `generated/`).
- **Secondary: change size in the file.** Lines added plus deleted in the graded file, as
  log(1 + n).

## Model

OLS on change events, standard errors clustered by file (CR1):

```
log(1 + breadth) ~ score/10 + log lines + (log lines)^2 + log(1 + prior commits)
                   + fix commit (FIX_MESSAGE of M2) + log(1 + author's commits in the
                   365 days before grading) + repository
```

Size enters as a quadratic in log lines, never as a divisor (Chowdhury et al. 2022: density
normalization leaves size in). The result is reported as a ratio per 10 score points:
exp(coefficient), the change in the geometric mean of (1 + breadth).

## Decision rule (primary outcome, per 10 points, 95% CI)

- **Narrower changes (supports the claim):** ratio ≤ 0.95 and upper bound < 1.
- **No meaningful effect:** whole interval inside 0.95–1.05.
- **Wider changes:** lower bound > 1.
- **Inconclusive:** anything else.
- **Underpowered:** fewer than 500 events or 200 files after exclusions; then no verdict.

The result is published whatever it shows, with the M2/M2b/M2c results beside it.

## Added value

5-fold cross-validation with files (not events) as the fold unit: out-of-sample mean squared
error of the model without the score against the model with it, as a percent reduction.

## Sensitivity checks (reported, not used for the verdict)

1. Files with a full 90-day lookback only (`lookback.csv`).
2. Commits that change at most 30 files.
3. Size cells: repository × within-repository quintile of lines as fixed effects instead of the
   quadratic (the regression form of matching on size).
4. JavaScript/TypeScript and Python apart.
5. The secondary outcome under the same model.

## Exploratory (labelled as such)

- The criteria analysability, cohesion and testability (1–5, from `criteria.csv`) in place of the
  score, one at a time, per 1 point.
- Number of change events per file in the window (change-proneness), not modelled for a verdict.

## Known limits

- Breadth also depends on what the change is for; the fix flag and the author's experience hold
  only part of that.
- Commit messages and pull-request conventions differ by repository; repository fixed effects hold
  the level, not the mix.
- Observational: a link would still not show that raising a score narrows later changes. X3
  (changes after MergeGrade fix commits) and X1 (agent minimal pairs) address cause.

## Amendment 1 (2026-12-08, after collection, before any result was seen)

Step 19 stopped with a singular matrix on the collected data; no estimate was printed. Cause: the
cross-validation built repository indicators from all events, so a small repository missing from
a training fold left an all-zero or collinear column. Indicators are now built per training fold
(a test event of a repository absent from training uses the baseline). Sensitivity and
exploratory models whose design cannot be fitted are reported as "not estimable" instead of
stopping the run; the primary model is unchanged and still stops on any error. Outcomes, model,
exclusions and the decision rule are unchanged.
