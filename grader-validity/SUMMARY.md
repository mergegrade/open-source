# Grader validity: what the experiments show (2026-12-11)

Every experiment below was preregistered before its scores or labels existed; verdicts follow
the preregistered rules. Details, data and code are in the linked result files.

## Results that hold

| # | Question | Data | Key number | Verdict |
|---|---|---|---|---|
| V1 | Same file, same score? | 100 files × 5 scorings | ICC 1.000; every rescoring identical | **pass** ([results-v1](results-v1.md)) |
| V1 | Score unmoved by edits that don't change maintainability? | 216 reformat / reorder / import-sort variants | 97.7% within 2 points (mean move 0.6) | **pass** |
| V1 | Score drops when code is made worse? | 5 decided degradation rules (naming, comments, error handling, dead code, types) | 5 of 5 drop; the targeted criterion drops most every time | **pass** |
| V3 | Agrees with human experts? | 304 Java files rated by experts (Schnappinger et al. 2020), 5 projects | Same-size concordance 0.797 (CI 0.739–0.851); AUC 0.938 for below-median files; ordinal logit p = 5e-19 beyond size | **pass** ([results-v3](results-v3.md)) |
| V4 | Do real reviewers flag the low-scoring files? | 154 open-source PRs, 745 files, 188 flagged for maintainability by reviewers | Within the same PR, controlling size: OR 0.596 per 10 points (CI 0.403–0.881, p = 0.0095), i.e. about 40% lower odds of being flagged per 10 points | **pass** ([results-v4](results-v4.md)) |

In plain words: the score is **stable** (V1), **responds to the problems it names** (V1),
**matches expert judgement** (V3), and **predicts which files real reviewers flag** (V4).

## Supporting, not confirmatory

- **V2b sensitivity set** (all human-labelled refactors, 65 commits): refactors raised the
  score in 76.4% vs 52.8% of matched controls, difference 23.6 points (CI 7.1–40.0), which
  meets the pass rule. The preregistered main set (57 commits) was inconclusive (16.4 points,
  CI −1.7 to 34.4). Direction is consistent; the sample is small. ([results-v2b](results-v2b.md),
  [results-v2b-all](results-v2b-all.md))
- **V2c, larger refactor test** (added 2026-12-13; 600 new candidates from 144 repositories, labelled by Aside,
  which matched V2's independent audit on 36 of 40; 143 matched pairs from 118 refactor commits):
  refactors raised the score in 60.1% vs 42.7% of same-repository controls, difference 17.5 points
  (CI 5.4–29.5). Verdict **inconclusive** only because the refactor share is under the 65% bar; the
  difference and CI meet theirs, so the **direction is confirmed**. The size is small: mean change
  +0.58 vs +0.02 points, and with file size and churn controlled the refactor effect is 0.07 points
  (CI −0.53 to 0.67). Leaving out the 3 split-out pairs changes nothing; pooled with V2b (204 pairs,
  descriptive) 63.7% vs 46.6%. A Claude labeller was tried first and dropped (78.7%, then 68.9% after
  rewording, both under 85% agreement with Aside). Scoring cost $0.55. ([results-v2c](results-v2c.md))
- **V5, criteria vs simple code measures:** 5 of 6 move in the expected direction beyond size,
  but only `types` (ρ 0.56) reaches the preregistered strength; `error_handling` just misses
  (−0.40). Verdict "not shown". ([results-v5](results-v5.md))

- **V6, GoodCodeBench** (1,239 agent patches on 91 informative tasks, three LLM judges as the standard):
  within a task, the patch all three judges approved leaves the reviewed file scoring higher in 61.2%
  of (approved, rejected) pairs (CI 56.5–66.2%), against 49–55% for every Lizard delta and for line
  count. The preregistered model, which also controls for file length and patch size, is
  **inconclusive** (OR 1.21 per 10 points, CI 0.52–2.82): within a task the score moves with how much
  the patch shortened the file, and this data cannot separate the two. Same agreement with each of
  the three judges (no Claude-judge bias), on the product path and the research path. Scoring the
  whole benchmark cost **$2.74** (1,356 files, 28 min). ([results-v6](results-v6.md))

## Not shown, and what it means

- **V2 refactor commits:** the commit-message labels were wrong too often (15 of 40 real
  refactors), so the clean test fell back to conventional commits and was inconclusive.
  A label problem, not evidence against the score.
- **`comments` criterion:** files with more comment lines score *lower* on comments (ρ −0.24).
  The measure counts license headers and commented-out code; the criterion asks whether
  decisions are explained. Worth reviewing the rubric wording.
- **Maintainability index MI-1/MI-2** (weights fitted on V3): no better than the current total
  on V4 (concordance 0.577 vs 0.598, inconclusive). **Keep the current total.**
- **The 8 LLM criteria alone** predict V4 flags less steadily (OR 0.400 per point, CI crosses 1)
  than the total with the measured metrics. The measured metrics add value.

- **MergeReady pilot** (a coding agent with the MergeGrade check in its loop, 6 bug-fix tasks × 5 runs
  per arm; `../mergeready-pilot/results-pilot.md`): merge-ready +6.7 points (CI −10 to +23), solved
  −13 points (CI −33 to 0); the preregistered rule says report and stop. The gate (do not lower a
  changed file's score) barely acted: 25 of 30 first checks passed and scores moved +0.65 on average,
  because a small fix hardly moves a whole-file score. The "trustworthy" drop in arm B is an artefact
  of hiding the check from the judges while the agent's report still mentions it. A follow-up with
  stricter bars (absolute 85 vs start + 5) is preregistered (`PREREGISTRATION-GATE.md`), not yet run.

## Limits

- Effect sizes are moderate: within a PR the flagged file scores lower 59.8% of the time.
  The score ranks files well in aggregate; it is not a per-file oracle.
- V3 is Java only; V4 is JS/TS (significant) and Python (same direction, 56 PRs, CI crosses 1).
- V4 labels are model labels checked against an independent blind labeller (95% agreement on
  40, after one disclosed relabelling of over-called "maintainability" labels; Amendment 2).

## Claims this supports

- "MergeGrade's score is deterministic and stable under formatting-only changes."
- "Files MergeGrade scores lower are the ones human experts rate less maintainable (AUC 0.94
  on an independent expert dataset)."
- "In real open-source PRs, files scoring 10 points lower had about 1.7× the odds of drawing a
  maintainability comment from reviewers."
- "When developers refactor a file, its score rises more often than for other changes in the same
  repositories (60% vs 43%), though by well under a point on average." (V2c, direction only.)
- "Among agent patches for the same maintainability request, the one AI reviewers approve scores
  higher about 61% of the time, more often than static metrics pick it (49–55%), at about $0.002 a
  file." (Not yet: "independently of how much the patch changed".)
