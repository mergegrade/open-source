# MI-1: maintainability index fitted on V3 (Java, expert ratings)

Files: 304 in 5 projects. Weights frozen in `mi-weights.json` before any V4 label or score exists.

## Weights (ordinal logit beyond log(lines), negatives removed)

| criterion | weight | share of index |
|---|---|---|
| cohesion | 0.000 | 0.0% |
| analysability | 2.693 | 63.0% |
| naming | 0.000 | 0.0% |
| error_handling | 0.193 | 4.5% |
| types | 0.000 | 0.0% |
| testability | 0.235 | 5.5% |
| comments | 0.930 | 21.7% |
| dead_code | 0.225 | 5.3% |

## Leave-one-project-out, same-size concordance (held-out project, lines quartiles within it)

- Pooled: index **0.792**, current total 0.779, equal-weight LLM mean 0.775, fewer lines 0.655.
- **Rule: index ≥ total → V4 test is confirmatory.**

| held-out project | files | index | total | LLM mean | fewer lines |
|---|---|---|---|---|---|
| aoi | 73 | 0.708 | 0.663 | 0.643 | 0.536 |
| argoUML | 74 | 0.813 | 0.869 | 0.881 | 0.802 |
| diarymanagement | 11 | 1.000 | 0.929 | 1.000 | 0.643 |
| jsweet | 73 | 0.868 | 0.916 | 0.944 | 0.764 |
| junit4 | 73 | 0.863 | 0.736 | 0.708 | 0.537 |

In-sample (not a test; weights fit on these files): index 0.836, total 0.797, LLM mean 0.783.
