# Does a MergeGrade score predict bugs? (validity study, 2026)

A low code quality score is only worth acting on if it says something about what happens next.
This study grades source files of 30 public repositories as they were on **2026-06-01**, then
counts which of those files needed a defect fix in the **90 days** after. If MergeGrade works,
low-scoring files should need fixes more often than high-scoring ones, even for files of the
same size and the same amount of other change.

It is the file-level design of [Tornhill and Borg, "Code Red" (2022)](https://arxiv.org/abs/2203.04374),
run on public code so anyone can repeat it. We publish the result whatever it shows.

## Method

- **Repositories:** [`repos.txt`](repos.txt), fixed before any grading: 18 JavaScript/TypeScript and
  12 Python projects, each active through 2026.
- **Files:** for each repository, MergeGrade grades the up to 60 source files most recently
  changed before its 2026-06-01 commit, the same selection as a public grade on mergegrade.dev.
- **Score:** the file's MergeGrade score (0–100) with the rubric of the grading day.
- **Outcome:** a commit on the default branch in the next 90 days that touched the file and whose
  message matches `fix`, `bug`, `revert` or `hotfix` as a word (`FIX_MESSAGE` in `study.mjs`).
- **Analysis:** fix rate by score quartile; relative risk of the lowest against the highest
  quartile with a 95% interval; logistic regression of "fixed" on score, log lines, log other
  commits and the repository (fixed effects).

### Known limits

- Commit messages are a noisy label: some fixes do not say "fix", and some "fix" commits fix
  typos or tests.
- A file renamed in the 90 days loses its later history.
- Busy files are both more likely to be fixed and more likely to be graded (the selection
  favours recently changed files); "other commits" in the regression is there to hold that.
- Association, not causation.

## Run it

Node 18 or later, no dependencies. `GITHUB_TOKEN` is any read-only token.

```sh
GITHUB_TOKEN=... node 1-resolve-commits.mjs            # commits.csv: each repo's commit on 2026-06-01
MERGEGRADE_INTERNAL_TOKEN=... node 2-grade.mjs         # operator only: grades each commit (source 'study')
```

Step 3 exports the file scores from MergeGrade's database within 7 days of grading (operator only):

```sh
npx wrangler d1 execute mergegrade-prod --remote --json --command "
  SELECT g.full_name AS repo, g.sha, json_extract(f.value, '$.path') AS path,
         json_extract(f.value, '$.score') AS score, json_extract(f.value, '$.lines') AS lines
  FROM public_grades g, json_each(g.feed_json) f
  WHERE g.source = 'study' AND g.status = 'done'" > grades.json
node 3-export.mjs grades.json                          # scores.csv
```

Then anyone can repeat the rest from the published `scores.csv`:

```sh
GITHUB_TOKEN=... node 4-outcomes.mjs                   # outcomes.csv: commits and fixes per file
node 5-analyze.mjs                                     # results.md
npm test                                               # stats and study logic tests (node --test)
```

`commits.csv`, `scores.csv`, `outcomes.csv` and `results.md` are committed with each run.

## M2b: which criteria predict fixes? (2026-12)

The first run found that the total score's link to fixes is mostly file size (results.md). The
total mixes ten criteria and includes file length, so a criterion that carries signal of its own
could be hidden. M2b asks it directly, on the same files and outcomes, with no new grading: the
criterion judgments of every graded file are still in MergeGrade's file cache, keyed by git blob.

Fixed before analysis (`criteria.mjs`, `criteria-analysis.mjs`):

- **Control for activity before grading**, not during the outcome window: commits that touched
  the file in the 90 days up to 2026-06-01. The same-window control of the first run is kept as a
  sensitivity check.
- **One model per criterion:** fix ~ criterion (1–5) + log lines + log prior commits + repository.
  file_length is left out (it is size). Holm adjustment over the nine criteria.
- **Hypotheses:** lower error handling, analysability, cohesion and testability mean more fixes.
  The other five criteria are exploratory.
- **Added value:** all nine criteria against size and prior activity alone, by likelihood-ratio
  test and 5-fold cross-validated AUC.
- **Sensitivity:** same-window control; judgments with confidence ≥ 0.5; JS/TS and Python apart.

```sh
GITHUB_TOKEN=... node 6-blobs.mjs                      # blobs.csv: each graded file's git blob
GITHUB_TOKEN=... node 7-prior.mjs                      # prior.csv: commits in the 90 days before
node 8-criteria.mjs sql                                # criteria-query.sql (operator only, next line too)
npx wrangler d1 execute mergegrade-prod --remote --json --command "$(cat validity-study/criteria-query.sql)" > criteria.json
node 8-criteria.mjs csv criteria.json                  # criteria.csv
node 9-criteria-analyze.mjs                            # results-criteria.md
```

## M2 refit: the total score with prior activity (2026-12)

M2 held activity with commits in the same 90 days as the outcome, which a reviewer cannot know
when a PR opens and which include the fixes' own neighbours. Step 16 refits the total-score model
with the prior-90-day commits from step 7 instead: fix ~ score + log lines + log prior commits +
repository, a likelihood-ratio test of adding the score, and 5-fold cross-validated AUC as each
block is added. No new grading or GitHub calls.

A file added during the prior window has fewer days to collect prior commits, so step 17 marks
which graded files existed at their path when the window opened (from a clone; commits and trees
only), and step 16 then adds a refit on those files alone.

```sh
node 17-lookback.mjs <clones-dir>                      # lookback.csv; <clones-dir>/<owner>__<name>
node 16-prior-refit.mjs                                # results-prior.md
```

## M2c: do low scores make later changes cost more? (2026-12)

M2 and M2b found no link to defect fixes beyond size and activity. Published work links code
quality more to development time than to defects (Tornhill and Borg 2022), so M2c changes the
outcome to maintenance cost. The unit is a merged pull request (bots excluded) that touched graded
files in the 90 days after grading. Fixed before analysis (`cost.mjs`):

- **Primary outcome:** log hours from opening to merge. Secondary: log review and discussion
  comments, log commits in the pull request.
- **Model:** OLS on the lowest score among the graded files it touched (per 10 points), holding the
  touched files' mean log lines, the pull request's log changed lines and log file count, whether
  the author is a maintainer (OWNER, MEMBER, COLLABORATOR), and the repository.

```sh
GITHUB_TOKEN=... node 10-prs.mjs                       # prs.csv (about 4,000 API calls)
node 11-cost-analyze.mjs                               # results-cost.md
```

## H4: exception-handling anti-patterns (2026-12)

de Pádua and Shang (MSR 2018) found two of seventeen exception-handling anti-patterns linked to
defects: empty handlers and catch-all handlers. H4 counts them by rule in each graded file
(`patterns.mjs`; no LLM) and tests, holding log lines, log prior commits and the repository:
any empty or comment-only handler; the number of swallowing handlers (empty or log-only); and in
Python, bare or broad excepts. A last model adds M2b's error_handling score to see whether the
rule sees something the judgment misses.

```sh
GITHUB_TOKEN=... node 12-patterns.mjs                  # patterns.csv (one call per blob)
node 13-patterns-analyze.mjs                           # results-patterns.md
```

## H6: do score drops lead to fixes? (steps 14–15)

The "drop" hypothesis behind the merge gate: a pull request that lowers a file's score leads to more later bug fixes on that file than one that raises it. The predictor is the change in the same file's score across the pull request, so the file's size, which explained most of M2, cancels out.

- Sample: for each graded file, the earliest merged pull request in `prs.csv` (bots excluded) into the study branch (`commits.csv`) that changed it in place (same path, code file).
- Scores: the file just before (the merge commit's first parent) and just after (the pull request's blob), both with the production engine through `POST /internal/score-file` (cached by blob, no daily cap). This path has no ESLint counts, so scores can differ slightly from a PR check; both sides are scored the same way.
- Outcome: a fix commit (same message rule as M2) on the file in the 90 days after the merge. Controls: log lines after, log churn of the change, log commits in the 90 days before, repository.
- Named before analysis: primary = score change per −10 points; then dropped ≥2 vs not, dropped ≥2 vs rose ≥2, and the change holding the score before.
- Caveat: a rebase merge's `merge_commit_sha` is the last rebased commit, so its parent may already hold part of the change.

```
GITHUB_TOKEN=... INTERNAL_TOKEN=... node 14-deltas.mjs   # deltas.csv; resumable via .h6-progress.jsonl
node 15-delta-analyze.mjs                                 # results-delta.md
```

## X2: do better-scored files make later changes narrower? (2026-12)

M2c found no link between scores and pull-request cost. X2 measures maintainability more
directly: when a graded file is changed in the 180 days after grading, how many other source
files change in the same commit? The design, outcome, model and decision rule were fixed before
collection in [`X2-PREREGISTRATION.md`](X2-PREREGISTRATION.md). No new grading and no API calls:
only local clones.

```sh
node 18-x2-changes.mjs <clones-dir>                    # x2-changes.csv; <clones-dir>/<owner>__<name>
node 19-x2-analyze.mjs                                 # results-x2.md
```
