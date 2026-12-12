# What the grader-validity results point to: hypotheses and the test plan

Written 2026-12-12 KST, after V6, V6b, V6c, V6d, W6, the score-jitter check and the gate experiment.
These are hypotheses, not findings. Each lists the evidence that suggests it and a test that could
show it wrong. The user asked to record them and to plan preregistered tests of items 1 and 2 of the agreed list (E1, E2). The agreed plan is also in the project doc "유지보수성 채점기의 본질적 문제: 가설과 검증 계획".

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

## Test plan

Each step is preregistered and committed before any score it uses exists, runs the engine locally with
`wrangler dev` (production not called), and is reported before the next starts. Nothing below has
been preregistered, scored or paid for yet; each waits for the user to start it.

### Step 1: E1, form-only sensitivity check (tests H3; about US$1)

- 60 real pull-request files (TypeScript, JavaScript, Python), each scored as is and after edits that
  change only the code's form, not its behaviour:
  - **N1 reformat:** whitespace, line breaks and formatting only.
  - **N2 reorder:** top-level functions in a different order.
  - **S1 split:** half of the functions moved to a sibling file (both files scored).
  - **P1 rename (positive control):** identifiers renamed to meaningless names, which should lower
    the score; if it does not, the check cannot detect anything.
- Neutral edits (N1, N2) should leave the score within a small band; S1 shows how much splitting
  alone moves the score (the "short means clean" shortcut). Bands and readings fixed in its
  preregistration.

### Step 2: E2, direct before/after comparison on GoodCodeBench (tests H2; about US$10–14)

- On the experiment branch only, an operator mode that sends the judge the before and after versions
  of the reviewed file and asks, for each of the eight judged criteria, which is easier to maintain
  (before / after / no difference). Each run is asked in both orders and the two are averaged, to
  cancel position bias. Run score: mean over criteria of (+1 after better, 0 no difference, −1 before
  better), production weights.
- 15 development tasks first, to settle the prompt; then the prompt is frozen and preregistered and
  run on the remaining test tasks (about 76) with V6's labels, size covariates and subsets.
- Stop if, on the development tasks, the two orders agree on the direction of fewer than 60% of
  criterion judgements.
- Primary test: conditional logit by task with V6's size covariates, score entered per within-task
  SD so it sits on the same unit as the single-file score; plus the concordance difference against
  the single-file score on the same pairs, and the V6b subsets.

### Later follow-up: patch-level scoring (tests H1; about US$9–12)

- Score every code file a patch touches, before and after, combined as a line-weighted mean, against
  the single-file score. A draft preregistration exists locally (`V6E-PREREGISTRATION.md`, not
  committed); it is on hold until E1 and E2 are done and the user picks it.
