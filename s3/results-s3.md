# S3 stage 1: results

Written by `s3_analyze.py`. Rules: `PREREGISTRATION-S3.md`.

Rows 600. Test repositories: status {'ok': 396, 'error': 4}, 100 repositories with at least one pair. Dev repositories: status {'ok': 200}.
Which commit was graded (test, graded rows): {'no_feedback': 193, 'before_feedback': 187, 'first_source_commit': 16}. Merged PRs with commits after the graded one: 64 of 198.

## A. Test repositories (the verdicts)

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lines | baseline | 100 | 392 | 235 | 154 | 3 | 60.4 | 54.2 to 66.8 | 60.3 | +0.0 | +0.0 to +0.0 | 93 | 64.5 | separates |
| files | baseline | 100 | 392 | 183 | 166 | 43 | 52.4 | 45.3 to 59.9 | 52.2 | -8.2 | -13.1 to -3.3 | 81 | 45.7 | not shown |
| tests | baseline | 100 | 392 | 66 | 66 | 260 | 50.0 | 37.3 to 61.9 | 50.0 | -10.3 | -19.3 to -1.9 | 24 | 54.2 | not shown |
| score | product | 100 | 390 | 189 | 199 | 2 | 48.7 | 42.2 to 55.1 | 48.7 | -11.9 | -20.1 to -4.1 | 95 | 50.5 | not shown |
| gate | product | 100 | 390 | 104 | 60 | 226 | 63.4 | 53.5 to 73.4 | 55.6 | -5.0 | -11.1 to +1.2 | 32 | 65.6 | separates beyond size |
| min_delta | product | 98 | 365 | 198 | 154 | 13 | 56.2 | 50.3 to 62.3 | 56.0 | -5.5 | -12.5 to +1.6 | 86 | 61.6 | not shown |
| size_warning | product | 100 | 392 | 64 | 45 | 283 | 58.7 | 44.7 to 72.0 | 52.4 | -7.9 | -13.3 to -2.8 | 12 | 75.0 | not shown |
| unfinished | candidate | 100 | 392 | 21 | 11 | 360 | 65.6 | 40.5 to 91.7 | 51.3 | -9.1 | -15.3 to -3.1 | 8 | 75.0 | no verdict |
| mixed | candidate | 100 | 392 | 0 | 4 | 388 | 0.0 | 0.0 to 0.0 | 49.5 | -10.8 | -17.2 to -4.7 | 1 | 0.0 | no verdict |

## Beside: PR score in parts of the test sample (no verdict is read from these)

**score, PRs whose first-opened commit is known**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| score | product | 98 | 363 | 175 | 186 | 2 | 48.5 | 41.8 to 55.1 | 48.5 | -12.8 | -21.4 to -4.7 | 90 | 51.1 | not shown |

**score, agent Claude_Code**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| score | product | 35 | 104 | 49 | 54 | 1 | 47.6 | 35.8 to 59.5 | 47.6 | -21.6 | -35.8 to -6.7 | 26 | 53.8 | not shown |

**score, agent Copilot**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| score | product | 27 | 91 | 53 | 38 | 0 | 58.2 | 45.3 to 70.7 | 58.2 | -4.9 | -20.7 to +11.3 | 24 | 70.8 | no verdict |

**score, agent Cursor**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| score | product | 6 | 20 | 11 | 9 | 0 | 55.0 | 25.0 to 79.2 | 55.0 | +5.0 | -35.7 to +29.2 | 5 | 40.0 | no verdict |

**score, agent Devin**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| score | product | 5 | 16 | 4 | 12 | 0 | 25.0 | 0.0 to 57.1 | 25.0 | -28.1 | -62.5 to +10.7 | 3 | 33.3 | no verdict |

**score, agent Google_Jules**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| score | product | 1 | 4 | 0 | 4 | 0 | 0.0 | 0.0 to 0.0 | 0.0 | +0.0 | +0.0 to +0.0 | 1 | 0.0 | no verdict |

**score, agent OpenAI_Codex**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| score | product | 17 | 42 | 25 | 17 | 0 | 59.5 | 43.9 to 75.6 | 59.5 | +2.4 | -17.8 to +23.3 | 7 | 42.9 | no verdict |

## Dev repositories (the checks were tuned here; no verdict is read from these)

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lines | baseline | 50 | 200 | 133 | 65 | 2 | 67.2 | 58.1 to 75.8 | 67.0 | +0.0 | +0.0 to +0.0 | 27 | 37.0 | separates |
| files | baseline | 50 | 200 | 106 | 65 | 29 | 62.0 | 52.0 to 72.3 | 60.2 | -6.8 | -14.5 to +0.5 | 20 | 50.0 | separates, not beyond size |
| tests | baseline | 50 | 200 | 39 | 43 | 118 | 47.6 | 31.6 to 63.6 | 49.0 | -18.0 | -30.7 to -4.7 | 9 | 66.7 | not shown |
| score | product | 50 | 198 | 100 | 96 | 2 | 51.0 | 42.9 to 59.0 | 51.0 | -16.2 | -28.8 to -2.8 | 27 | 55.6 | not shown |
| gate | product | 50 | 198 | 76 | 23 | 99 | 76.8 | 64.9 to 86.9 | 63.4 | -3.8 | -12.7 to +5.3 | 12 | 75.0 | separates, size control not readable |
| min_delta | product | 50 | 180 | 106 | 65 | 9 | 62.0 | 52.1 to 71.3 | 61.4 | -3.6 | -13.7 to +7.3 | 26 | 61.5 | separates, not beyond size |
| size_warning | product | 50 | 200 | 57 | 23 | 120 | 71.2 | 56.2 to 84.9 | 58.5 | -8.5 | -15.2 to -1.7 | 4 | 50.0 | separates, size control not readable |
| unfinished | candidate | 50 | 200 | 10 | 0 | 190 | 100.0 | 100.0 to 100.0 | 52.5 | -14.5 | -23.5 to -5.2 | 2 | 100.0 | no verdict |
| mixed | candidate | 50 | 200 | 0 | 2 | 198 | 0.0 | 0.0 to 0.0 | 49.5 | -17.5 | -25.7 to -9.0 | 0 |  | no verdict |

## B. The candidate checks themselves

Planted cases of the unfinished-change check: found 28 of 29 (96.6%), flagged 0 of 30 complete changes (0.0%): **pass**.

Reading, unfinished: 17 of 23 items real by both readers (73.9%; by reader {'aside': 17, 'codex': 17}; drawn 23): **fail**.
Reading, mixed: 0 of 2 items real by both readers (0.0%; by reader {'aside': 0, 'codex': 0}; drawn 2): **no verdict**.

Stage B by check: unfinished **fail**, mixed **no verdict**.

## What the preregistered table says

- PR score does not separate beyond size; gate does: no claim from the score, and the other signal is a lead to confirm on a new sample.
- unfinished: not built (A: no verdict; B: fail).
- mixed: not built (A: no verdict; B: no verdict).
