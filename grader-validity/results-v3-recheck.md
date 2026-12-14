**Recheck not in any preregistration** (asked for on 2026-12-14 after DT's guard G2 found the current engine reproduced only 3 of 20 stored V3 scores). V3's original rule is applied unchanged.

# V3 recheck: the Java expert test with the current engine

Engine: mergegrade-app main 81171d0 under local `wrangler dev`, noCache, as Java (`languageName`), one request at a time; production not called. Files scored in both runs: 304. Scores: `v3-recheck-scores.jsonl`. Labels stay in `data-v3/` and are not printed.

## Verdict by V3-PREREGISTRATION's rule (positive coefficient with LR p < .01, and concordance ≥ 0.65)

- **Current engine (2026-12-14):** score coefficient 0.160 per point, LR p = 1.5e-14; same-size concordance 0.775 (95% CI 0.708 to 0.833) → **pass**.
- Stored scores (2026-12-09, same files): score coefficient 0.188 per point, LR p = 5.3e-19; same-size concordance 0.797 (95% CI 0.739 to 0.851) → **pass**.
- LLM criteria only, current engine: coefficient 3.572, LR p = 9.1e-14; concordance 0.755.

## How the scores changed (current − stored, points)

- Mean -1.08, median -1.1; 5th–95th percentile -4.7 to +2.6; range -8.6 to +5.4.
- Within 0.1: 3.0%; within 2: 56.6%; lower: 67.1%; higher: 32.2%.
- Spearman of the change with log(lines): +0.26.

| criterion | mean change (1–5) | share of files changed |
|---|---|---|
| cohesion | +0.003 | 13.2% |
| analysability | +0.006 | 11.5% |
| naming | -0.007 | 11.8% |
| error_handling | +0.378 | 90.5% |
| types | -0.381 | 90.8% |
| testability | -0.349 | 92.4% |
| comments | -0.049 | 52.3% |
| dead_code | +0.001 | 45.1% |
| file_length | +0.000 | 0.0% |
| unchecked_casts | -0.042 | 3.6% |

| project | files | mean change |
|---|---|---|
| aoi | 73 | +0.10 |
| argoUML | 74 | -0.40 |
| diarymanagement | 11 | -0.40 |
| jsweet | 73 | -2.43 |
| junit4 | 73 | -1.71 |
## Why the scores moved (from mergegrade-app history, read only)

Between V3's scoring (2026-12-09) and 81171d0 the app gained Java-specific judge wording (4e1a929,
D-126, 2026-12-11) and Java analyzer metrics (84e22e6, D-127). The change sits almost entirely in
error_handling (+0.38), types (−0.38) and testability (−0.35), each moved on about 90% of files,
which fits rubric wording written for Java rather than drift. The test still passes with the current
engine; its strength is a little lower (concordance 0.775 against 0.797, CIs overlapping).

For DT: G2 compared revised scores (Java wording) with stored scores (pre-Java wording). Against the
current engine's scores on the same 304 files, revised − current concordance is reported below.
- **G2 recomputed against the current engine (descriptive; DT's verdict was already fixed by its primary):** same-size concordance (pairs within project and lines quartile, as in G2) on 304 files: current 0.749, revised 0.749, revised − current +0.000 (95% CI -0.019 to +0.021, bootstrap of files within project, 2,000, seed 20261225); bar lower > −0.02 → holds.

