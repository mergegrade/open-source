# MI-1 overfitting checks on V3 (exploratory)

The frozen weights (`mi-weights.json`) are unchanged by this analysis.

## 1. Optimism (same-size concordance inside each project, pooled)

- Index: in-sample 0.823, leave-one-project-out 0.792 → optimism +0.030.
- Current total (no fitting): 0.779; equal-weight LLM mean 0.775.
- LOPO gain of index over total: +0.014 (95% CI -0.048 to +0.056, files resampled within project, 2000 resamples).

## 2. Simpler indexes (no fitting, same pairs)

- Analysability only: 0.828; analysability + comments, equal weights: 0.806.

## 3. Weight shares: full fit, each LOPO fold, bootstrap

| criterion | full | without aoi | without argoUML | without diarymanagement | without jsweet | without junit4 | bootstrap median (2.5–97.5%) | bootstrap non-zero |
|---|---|---|---|---|---|---|---|---|
| cohesion | 0% | 0% | 0% | 0% | 0% | 0% | 0% (0%–9%) | 19% |
| analysability | 63% | 51% | 65% | 68% | 62% | 65% | 60% (45%–77%) | 100% |
| naming | 0% | 0% | 0% | 0% | 0% | 0% | 0% (0%–6%) | 14% |
| error_handling | 5% | 0% | 6% | 4% | 0% | 9% | 3% (0%–15%) | 68% |
| types | 0% | 5% | 0% | 2% | 0% | 0% | 0% (0%–10%) | 32% |
| testability | 6% | 6% | 13% | 3% | 5% | 0% | 4% (0%–16%) | 78% |
| comments | 22% | 19% | 15% | 20% | 28% | 21% | 20% (3%–40%) | 100% |
| dead_code | 5% | 18% | 0% | 4% | 5% | 5% | 5% (0%–13%) | 82% |
