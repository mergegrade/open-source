# V3 results: expert maintainability ratings (Schnappinger et al. 2020, Java)

Files scored: 304; expert levels [0, 1, 2, 3].

## Primary

- Ordinal logistic, expert ~ log(lines) + score: score coefficient 0.188 per point, LR p = 5.3e-19.
- Same-size concordance (within lines quartiles): 0.797 (95% CI 0.739 to 0.851, bootstrap over files, 1000).
- **Verdict: pass** (pass: p < .01 with a positive coefficient, and concordance ≥ 0.65).

## Secondary

- LLM criteria only: coefficient 3.999, LR p = 2.8e-17; concordance 0.783.
- Spearman with experts: score 0.790, lines -0.719.
- AUC for below-median expert rating (130 files): score 0.938, lines 0.894, 275-line rule 0.704.

| project | files | Spearman score–expert |
|---|---|---|
| aoi | 73 | 0.771 |
| argoUML | 74 | 0.829 |
| diarymanagement | 11 | 0.300 |
| jsweet | 73 | 0.528 |
| junit4 | 73 | 0.464 |
