# V6c: which score criteria carry the GoodCodeBench signal, and which carry the length effect (preregistration)

Written 2026-12-11 KST, before any per-criterion value in `v6-scores.jsonl` was read for this
question. The user approved it on 2026-12-11 (21:32 KST). No rescoring: the stored per-criterion
scores of V6 are recombined.

## Why

The file score is the weighted mean of ten criteria on 1-5, mapped to 0-100
(`app/src/scoring/weighting.ts`, rubric 2026-12-01): eight judged by Clef (cohesion 3, analysability
3, naming 2, error_handling 2, types 2, testability 2, comments 1, dead_code 1) and two measured
(file_length 1, unchecked_casts 1). `file_length` is 5 at 400 lines or fewer and 1 at 700 or more,
so shortening a file of 400-700 lines raises the score by up to about 5.6 points whatever else
changes. V6 could not separate the score from file length; V6b found the signal survives once
behaviour failures and multi-file patches are set aside. This step asks how much of each is due to
the length criterion and how much to the judged criteria.

## Score variants (fixed now)

Each is mapped to 0-100 as the engine does: `(weighted mean − 1) / 4 × 100`.

| id | criteria and weights |
|---|---|
| full | all ten (the production score; reference) |
| **no_length** | all but `file_length` |
| **llm_only** | the eight Clef criteria |
| single:<criterion> | one criterion alone, for each of the ten (descriptive) |

## Analyses

For each variant, on the same pairs and with the same code as V6 and V6b (`v6_analyze.py`,
`v6b_analyze.py`; bootstrap over tasks, 2,000 resamples, seed 20261215):

1. **V6 primary test**: conditional logit by task, `resolved ~ score/10 + log(after_lines) +
   log1p(changed_lines)` on all informative tasks; odds ratio per 10 points and 95% CI.
2. **Concordance** on all pairs, with bootstrap CI.
3. **Size-matched concordance** (V6b's definition) on all pairs.
4. **The V6b table**: concordance, size-adjusted odds ratio and size-matched concordance in subsets
   1, 2a, 2b and 3.

## Readings (fixed now)

- **The length criterion is the confound** if `no_length` passes the V6 primary test (OR CI lower
  bound > 1) while `full` did not, and its all-pairs concordance is no more than 2 points below
  `full` (61.2%). Then reweighting or reshaping `file_length` is the first engine change to test.
- **The judged criteria also follow length** if `llm_only` does not pass the V6 primary test. Then
  scoring only the changed regions (next step) is needed whatever happens to `file_length`.
- If both `no_length` and `llm_only` pass, the length criterion alone explains V6's inconclusive
  test.
- Single criteria: a criterion "carries signal" if its all-pairs concordance CI lower bound is above
  0.50; "follows length" if its Spearman correlation with `log(after_lines)` within task (values
  centred on the task mean) is below −0.2. Both are descriptive; no verdict depends on them.

Every variant is reported whatever it shows. No multiplicity correction; the two readings above are
the only conclusions drawn.

## Data

As V6: only aggregates are committed. Code: `v6c_analyze.py` → `results-v6c.json`, `results-v6c.md`.
