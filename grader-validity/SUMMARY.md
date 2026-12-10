# Grader validity: what the experiments show (2026-12-10)

Every experiment below was preregistered before its scores or labels existed; verdicts follow
the preregistered rules. Details, data and code are in the linked result files.

## Results that hold

| # | Question | Data | Key number | Verdict |
|---|---|---|---|---|
| V1 | Same file, same score? | 100 files × 5 scorings | ICC 1.000; every rescoring identical | **pass** ([results-v1](results-v1.md)) |
| V1 | Score unmoved by edits that don't change maintainability? | 216 reformat / reorder / import-sort variants | 97.7% within 2 points (mean move 0.6) | **pass** |
| V1 | Score drops when code is made worse? | 5 decided degradation rules (naming, comments, error handling, dead code, types) | 5 of 5 drop; the targeted criterion drops most every time | **pass** |
| V3 | Agrees with human experts? | 304 Java files rated by experts (Schnappinger et al. 2020), 5 projects | Same-size concordance 0.797 (CI 0.739–0.851); AUC 0.938 for below-median files; ordinal logit p = 5e-19 beyond size | **pass** ([results-v3](results-v3.md)) |
| V4 | Do real reviewers flag the low-scoring files? | 154 open-source PRs, 745 files, 188 flagged for maintainability by reviewers | Within the same PR, controlling size: OR 0.596 per 10 points (CI 0.403–0.881, p = 0.0095), i.e. a file 10 points higher is about 40% less likely to be flagged | **pass** ([results-v4](results-v4.md)) |

In plain words: the score is **stable** (V1), **responds to the problems it names** (V1),
**matches expert judgement** (V3), and **predicts which files real reviewers flag** (V4).

## Supporting, not confirmatory

- **V2b sensitivity set** (all human-labelled refactors, 65 commits): refactors raised the
  score in 76.4% vs 52.8% of matched controls, difference 23.6 points (CI 7.1–40.0), which
  meets the pass rule. The preregistered main set (57 commits) was inconclusive (16.4 points,
  CI −1.7 to 34.4). Direction is consistent; the sample is small. ([results-v2b](results-v2b.md),
  [results-v2b-all](results-v2b-all.md))
- **V5, criteria vs simple code measures:** 5 of 6 move in the expected direction beyond size,
  but only `types` (ρ 0.56) reaches the preregistered strength; `error_handling` just misses
  (−0.40). Verdict "not shown". ([results-v5](results-v5.md))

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
- "In real open-source PRs, files scoring 10 points lower were about 1.7× as likely to draw a
  maintainability comment from reviewers."
