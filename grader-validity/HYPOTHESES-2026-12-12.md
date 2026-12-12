# What the grader-validity results point to: hypotheses and the plan to test H1 and H2

Written 2026-12-12 KST, after V6, V6b, V6c, V6d, W6, the score-jitter check and the gate experiment.
These are hypotheses, not findings. Each lists the evidence that suggests it and a test that could
show it wrong. The user asked to record them and to plan preregistered tests of H1 and H2.

## Hypotheses

| id | hypothesis | evidence so far | test that could refute it |
|---|---|---|---|
| **H1** | The engine judges one file in isolation, not the change. Maintainability is relational (callers, conventions, boundaries between files), so a single-file view misses most of what separates good and bad patches. | 78% of rejected runs fail on behaviour or regressions (missed call sites, incomplete moves); dropping them lifts agreement from 61% to 68% (V6b 2b); 78% of patches touch several files; judging only the changed region did not help (V6d). | Score every file a patch touches (V6e). If agreement does not rise and the length tie stays, looking at more files is not the fix. |
| **H2** | An absolute 1–5 score per file cannot resolve a patch's small improvement. Patch quality is a difference; the difference of two coarse absolute scores is mostly noise and length. | Runs of a task differ by about 1.6 points on average; size-matched agreement is 58%; V6d spread scores further apart yet ranked worse. | Ask the same judge to compare before and after directly (V6f). If the direct comparison ranks no better than the score difference, coarseness is not the limit. |
| H3 | The judge uses "short means clean" as a shortcut. | Length tie survives removing the length criterion (V6c); the two weight-3 criteria follow length most (ρ −0.29, −0.34). | Quality-neutral edits that change only length (comments, blank lines, splitting a function without changing logic): the score should not move. |
| H4 | "Maintainability" is not one standard; what counts differs by language, domain and team. | Weights set on GoodCodeBench were worse on reviewer flags (V4) and Java experts (V3); the strongest criterion differs by dataset. | Score relative to the repository's own existing code; it should agree better across datasets than a universal rubric. |
| H5 | The score is useful to observe but fails as a target (Goodhart). | Stricter bars cut solved from 53% to 20–30%, doubled diff size, pushed changes out of scope; 1 of 60 attempts reached its bar. | A gate of "do not make it worse, no credit for out-of-scope changes" should keep the solved rate. |
| H6 | Approval is dominated by correctness; maintainability is a smaller second signal, so measuring a maintainability grader by approval understates it. | Agreement rises when behaviour failures are removed (V6b). | Evaluate on correct patches only; the signal should be clearer there than on all patches. |
| H7 | Part of the agreement is shared LLM taste between our judge and the benchmark's judges. | Benchmark labels come from three LLM judges. Against: agreement with Java experts (V3, human) is higher, 76.5%. | A small human-labelled set. |

Reading so far: H1 and H2 look the most basic. Scoring one file with an absolute score answers
"is this file pleasant to read", not "did this change leave the codebase easier to maintain"; H3 and
H5 look like the ways that mismatch shows up.

## Plan for H1 and H2

Both use GoodCodeBench (same runs, labels, subsets and bootstrap as V6–V6d), run the engine locally
with `wrangler dev` (production not called), and are preregistered and committed before any score
they use exists. Order: H1 first (its code is the ordinary engine), then H2 (needs a new judge mode
on the experiment branch). After each, the result is reported and the next one waits for the user.

### Step 1: H1, patch-level scoring (V6e)

- Draft preregistration: `V6E-PREREGISTRATION.md` (kept uncommitted until the user starts this run).
- Score every code file the patch touches, before and after; the run's score is the line-weighted mean
  over its touched files (primary), with the before-to-after change as secondary.
- Primary test as V6: conditional logit by task with size covariates over all touched files.
  Pass: OR per 10 points ≥ 1.25, CI lower bound > 1. Also: concordance difference against the
  single-file score on the same pairs (better: CI lower bound > 0; not worse: > −0.03).
- About 4,600 new requests, US$9–12, about 3 hours; stop at US$20.
- H1 is supported if patch-level scoring passes or ranks better; weakened if it changes nothing.

### Step 2: H2, direct before/after comparison (V6f)

- Engine: on the experiment branch only, an operator mode that sends the judge the before and after
  versions of the reviewed file and asks, for each of the eight judged criteria, which version is
  easier to maintain (before / after / no difference). Each run is asked twice with the order swapped,
  to cancel position bias; a preference counts only as the mean of both orders.
- Run score: mean over criteria of (+1 after better, 0 no difference, −1 before better), in [−1, 1],
  production weights. Because every run of a task shares the same before file, this is a relative
  score that is comparable within a task.
- Primary test: conditional logit by task with V6's size covariates; the score is entered per
  within-task SD so its OR can be put next to the single-file score's on the same unit. Pass: OR per
  within-task SD ≥ 1.25, CI lower bound > 1, ≥ 50 tasks. Also the concordance difference against the
  single-file score, the V6b subsets, and position-bias agreement between the two orders (reported).
- Setup check before scoring: on 30 seeded runs, the two orders must agree on the direction for at
  least 60% of criterion judgements; otherwise the judge cannot do the task reliably and the run stops.
- About 2,500 requests with two files each, US$10–14; stop at US$25.
- H2 is supported if the direct comparison passes and ranks better than the score difference;
  weakened if not.

### What follows

| H1 (V6e) | H2 (V6f) | next |
|---|---|---|
| supported | supported | prototype a pull-request comparison over all changed files (mock-up first) |
| supported | not | patch-level absolute scores for the product display; keep the gate as "do not make it worse" |
| not | supported | direct comparison of the reviewed change; then extend to several files |
| not | not | the judge itself is the limit: test H3 (length sensitivity) and build a human-labelled set (H7) |
