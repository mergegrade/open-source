# S3b: results

Written by `s3b_analyze.py`. Rules: `PREREGISTRATION-S3B.md`.

Rows 400, status {'ok': 393, 'error': 7}, 99 repositories with at least one pair.

## Primary: the gate. Verdict: **holds, size control not readable**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gate | product | 99 | 387 | 108 | 55 | 224 | 66.3 | 55.2 to 76.3 | 56.8 | -0.1 | -5.9 to +5.7 | 19 | 68.4 | separates, size control not readable |

The last column is S3's name for the same rule (separates beyond size = confirmed; not shown = not confirmed).

What the preregistered table says: Agrees, not separable from size: reported as that, no product change from this alone.

## Beside (no verdict is read from these)

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lines | baseline | 99 | 389 | 221 | 167 | 1 | 57.0 | 51.0 to 62.8 | 56.9 | +0.0 | +0.0 to +0.0 | 69 | 43.5 | not shown |
| score | product | 99 | 387 | 185 | 200 | 2 | 48.1 | 41.0 to 55.0 | 48.1 | -8.9 | -18.2 to +0.6 | 68 | 41.2 | not shown |
| min_delta | product | 95 | 347 | 204 | 133 | 10 | 60.5 | 53.1 to 67.8 | 60.2 | +2.7 | -5.0 to +10.7 | 59 | 55.9 | separates, not beyond size |
| size_warning | product | 99 | 389 | 75 | 57 | 257 | 56.8 | 44.9 to 67.7 | 52.3 | -4.6 | -10.5 to +1.2 | 11 | 45.5 | not shown |
| gate_new | product | 99 | 387 | 79 | 66 | 242 | 54.5 | 42.5 to 66.2 | 51.7 | -5.3 | -11.3 to +0.8 | 24 | 45.8 | not shown |
| gate_changed | product | 99 | 387 | 113 | 69 | 205 | 62.1 | 51.6 to 72.1 | 55.7 | -1.3 | -7.7 to +5.1 | 29 | 51.7 | separates, not beyond size |

**Gate, pairs where changed lines favour the closed PR**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gate | product | 77 | 166 | 24 | 36 | 106 | 40.0 | 25.4 to 56.9 | 46.4 | +46.4 | +40.6 to +52.3 | 10 | 70.0 | not shown |

**Gate, PRs whose first-opened commit is known**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gate | product | 96 | 340 | 87 | 53 | 200 | 62.1 | 50.7 to 73.5 | 55.0 | -0.7 | -7.2 to +6.1 | 18 | 66.7 | separates, size control not readable |

**Gate, pooled with S3's test repositories (a summary, not a test)**

| signal | family | repos | pairs | agree | against | ties | decided share % | 95% interval | all-pairs % | minus changed lines (points) | its interval | size-matched: decided | share % | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gate | product | 199 | 777 | 212 | 115 | 450 | 64.8 | 57.3 to 72.0 | 56.2 | -2.6 | -6.7 to +1.6 | 51 | 66.7 | separates beyond size |
