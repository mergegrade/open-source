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
