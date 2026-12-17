# Preregistration: S3b (does the gate agree with maintainers' merge decisions on a new sample?)

Written 2026-12-17 about 16:11 KST, before any repository of the new sample is screened. Approved by
the project owner on 2026-12-17 16:10 KST (the option "게이트를 새 표본에서 확인" on the card after
S3's report: 100 new repositories, the gate as the primary signal, the same tools, about US$5 and
half a day).

Known when this was written (`results-s3.md`, `results-s3-note.md`):

- On S3's 100 test repositories the PR score did not point at the merged PR (48.7%, 42.2 to 55.1).
  Changed lines did (60.4%, 54.2 to 66.8).
- The gate did: 63.4% (53.5 to 73.4) of 164 decided pairs, 21 of 32 among size-matched pairs. It
  was one of six signals beside the primary, so the registered reading was "a lead to confirm on a
  new sample". On the dev repositories it was 76.8% of 99 decided pairs (no verdict was read there).
- The gate's all-pairs share (55.6%) was not above that of changed lines (60.3%).

## Question

Among agent-written pull requests of the same repository, does the PR that passes MergeGrade's
gate get merged more often than the one that fails it, beyond what size says?

One primary signal: **`gate`**. Everything else is "beside".

## Sample

The walk of `s3_sample.py` (commit `99a9e64`) is **continued**: the same candidate list (sha256
`74d66bec1b2d458f…`), the same shuffled order of each group (`random.Random(20261217)` per group),
the same screen, the same per-repository order (merged PRs first, up to 6 tried of a kind, 2 and 2
needed), starting after the last repository S3's walk screened in each group. The first **60 js and
40 py** repositories to qualify are the sample (400 PRs), all with role `test`; there is no dev
part, because nothing is tuned. No repository of `s3-screen.csv` or of the slop samples can come
up again. `s3b-sample.csv` and `s3b-screen.csv` are committed before anything is graded.

## Grading

As S3: the commit "as first opened" by S3's three rules, the pinned set-up (mergegrade-app
`81171d0`, mergegrade-analyzer `7b5ffd1`, the local engine, research score, `noCache`),
`evaluateGate` with the default settings, files scored on their own, 10 minutes per PR, no re-run
of an `error`. The candidate checks of S3 are **not run** (their columns stay empty).

The runner gains two columns, written and committed before the first PR of this sample is graded,
from the misses `evaluateGate` already returns:

- `gate_new`: 1 when no new file misses its bar (0 when one does; empty when the PR has no scored file).
- `gate_changed`: 1 when no changed file falls under its own base score (same convention).

`gate` is 1 exactly when both are 1. Output: `s3b-prs.csv`, S3's columns plus these two.

## Verdict (primary: `gate`), by S3's rule for a flag, unchanged

Pairs, decided share, size-matched pairs (changed lines within a factor of 2) and intervals (5,000
resamples of repositories, seed 20261217) as in `PREREGISTRATION-S3.md`; computed by
`s3b_analyze.py`, committed with this document.

| verdict | rule |
|---|---|
| no verdict | fewer than 40 decided pairs |
| not confirmed | decided share under 60%, or the interval's lower bound at or under 50% |
| **confirmed** | 60% or more, lower bound above 50%, and 55% or more among size-matched pairs (20 or more decided ones) |
| holds, not beyond size | the first two hold and the size-matched share is under 55% |
| holds, size control not readable | the first two hold and fewer than 20 size-matched pairs are decided |

**Beside, by the same rule, no verdict read from them:** `lines`, `score`, `min_delta`,
`size_warning`, `gate_new`, `gate_changed`; the gate among pairs where changed lines favour the
closed PR; the gate without `first_source_commit` rows; and S3's test repositories pooled with
these (200 repositories), which is a summary, not a test.

## What follows (written before the data)

| result | what is done |
|---|---|
| confirmed | The gate, not the PR score, is the product's signal that agrees with what maintainers merge in agent PRs. A mock-up of a PR comment and first screen that lead with the gate result; the owner decides on it and on any public wording. No claim about bugs or cost follows from it. |
| holds, not beyond size / size control not readable | Reported as "agrees, not separable from size". No product change from this alone. |
| not confirmed or no verdict | S3's lead did not repeat. No product signal is said to agree with merge decisions; this line of experiments stops. |

## Stops and rules

US$10 of model cost. Otherwise as S3: the 4 GB disk guard, one heavy process, blobless clones
removed after each repository, no installs, no call to production, nothing written to any outside
repository or service. Committed: ids, numbers and verdicts only.

## Who does what

Cloud: this document, `s3b_analyze.py`, `test_s3b.py`, the analysis, the note, the documents.
Mac mini: the continued walk, the two columns in the runner, the grading, the pushes
(`s3b-sample.csv`, `s3b-screen.csv`, `s3b-prs.csv`) and a short end report.

## Limits known in advance

Those of S3: in many of these repositories the person who merges is the person who asked the
agent; closings have reasons no code signal sees; the graded commit is a reconstruction; agreement
with merging does not show that the gate measures maintainability. A second sample from the same
dataset repeats the dataset's biases.
