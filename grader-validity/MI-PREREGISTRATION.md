# MI-1: a maintainability index from the MergeGrade criteria (preregistration)

Written 2026-12-10 KST, before any V4 label (`v4-labels.jsonl`) or V4 score (`v4-scores.jsonl`)
exists. The weights are fitted on V3 and committed as `mi-weights.json` before V4 classification
starts; V4 is the held-out test.

## Question

The current total weights the criteria by the rubric's fixed points. Does a weighting learned from
expert maintainability ratings agree with an independent maintainability signal better than the
total does?

## Index (`mi_index.py`)

- Inputs: the 8 LLM criteria the production engine returns, each 0–5: cohesion, analysability,
  naming, error_handling, types, testability, comments, dead_code. `file_length` and
  `unchecked_casts` are left out (rule-based; size enters the models separately).
- Weights: ordinal logistic regression (logit link) of the V3 expert level on log(lines) plus the
  8 criteria. The criterion coefficients are the weights, so each shows what that criterion adds
  beyond file size. If any weight is negative, the most negative criterion is removed and the
  model refit, until none is negative (the index must never reward a worse criterion score).
- Index = 20 × the weighted mean of the criteria (weights normalised to sum 1), so 0–100 like
  the total.

## Fit and validation on V3 (`mi_fit.py`, run where the V3 labels are)

- Data: the 304 V3 files (Schnappinger et al. 2020 MainData, Java) with their committed scores
  (`v3-scores.jsonl`) and the expert levels in `data-v3/` (not committed, no licence stated).
- Leave-one-project-out (5 folds): weights fitted on 4 projects, index computed on the held-out
  one; same-size concordance inside the held-out project (lines quartiles within it), pooled over
  projects by pair count. Comparators on the same pairs: the current total, the equal-weight mean
  of the 8 criteria, and fewer lines.
- **Rule:** if the pooled LOPO concordance of the index is ≥ the total's, the V4 comparison below
  is confirmatory; otherwise it is reported as exploratory only.
- The frozen weights are those fitted on all 304 files. In-sample concordance is reported but is
  not a test.

## Test on V4 (`mi_v4.py`)

Same data, groups and informative PRs as V4 (`V4-PREREGISTRATION.md`), different languages
(TS/JS/Python) and a different signal (reviewer maintainability comments), so it is a transfer test.

- **Primary:** within-PR concordance (a flagged file has a lower value than a clean file of the
  same PR, ties one half) of the index minus that of the total, with a 95% paired bootstrap CI
  over PRs (2,000 resamples, seed 20261211).
- **Verdict:** **index better** if the lower bound > 0; **index worse** if the upper bound < 0;
  **same** if the CI lies within ±0.02; otherwise **inconclusive**. V4's minimum of 100
  informative PRs applies.
- **Secondary:** V4's primary model with the index in place of the total (OR per 10 points, V4's
  pass rule) next to the total.

## Limits stated in advance

- Trained on 304 Java files from 5 projects; the V3 scores were already seen when V3 was analysed
  (the labels were used only for V3's preregistered tests until now).
- The classic Maintainability Index was criticised for being mostly a size measure; here size is
  a separate term in every model and the index contains no size input.
- If V4 has no verdict (too few PRs) or the labels fail their audit, MI-1 has no V4 result.

Every result is reported whatever the verdict.

## Amendments

### Amendment 1 (2026-12-10 KST, before any V4 label or score; user decision)

The V3 overfitting check (`results-mi-overfit.md`, exploratory) found the MI-1 weight shape stable
(analysability and comments never zero), an in-sample optimism of 0.030, and a LOPO gain over the
total of +0.014 (95% CI −0.048 to +0.056), so MI-1 is not shown better than the total on V3. Two
simpler, unfitted indexes looked better on the same V3 pairs, but they were picked after seeing
MI-1's weights, so V3 cannot test them. They are added for V4 (`MI2` in `mi_index.py`):

- **MI-2a:** 20 × analysability.
- **MI-2b:** 20 × the mean of analysability and comments.

Test: as MI-1's primary (within-PR concordance minus the total's, paired bootstrap over PRs, same
verdict words), with Bonferroni over the two MI-2 comparisons (97.5% CIs). Also reported: OR per
10 points in V4's primary model. MI-1's primary test and its 95% CI are unchanged.
