# V5 results: criterion validity

M2 files: 1610. Partial Spearman ρ controlling log(lines); 95% bootstrap CI (1,000, seed 20261209).

| criterion | measure | expected | n | partial ρ | 95% CI | other criteria mean abs ρ | verdict |
|---|---|---|---|---|---|---|---|
| analysability | max indentation depth | − | 1610 | -0.25 | -0.30 to -0.20 | 0.08 | fail |
| naming | 1–2 character names share | − | 1397 | -0.30 | -0.35 to -0.25 | 0.17 | fail |
| comments | comment line share | + | 1555 | -0.24 | -0.29 to -0.19 | 0.05 | fail |
| error_handling | dummy/log-only handler share | − | 218 | -0.40 | -0.52 to -0.28 | 0.09 | fail |
| dead_code | within-file duplicated lines % | − | 1590 | -0.17 | -0.20 to -0.13 | 0.04 | fail |
| types | typedness (TS: −any/100 lines; Py: annotated params) | + | 1088 | 0.56 | 0.52 to 0.60 | 0.19 | pass |

**V5 verdict: not shown** (1 of 6 sufficient pairs pass; valid ≥ 4, weak 2–3).
## Reading (written after the analysis, not preregistered)

- Five of six pairs move in the expected direction beyond size, and every pair's ρ exceeds the
  same measure's mean |ρ| with the other criteria: the criteria track their own measures more
  than other criteria do. But only types reaches the preregistered strength (|ρ| ≥ 0.40);
  error_handling misses it narrowly (−0.3955, CI −0.52 to −0.28).
- comments runs the wrong way: files with a larger share of comment lines get lower comments
  scores, beyond size (−0.24; JS −0.32, Python −0.07). The comment-line share counts license
  headers, JSDoc boilerplate and commented-out code alike; the criterion asks whether
  non-obvious decisions are explained. They are different things, so this pair says little
  either way, but the claim "more comments, better comments score" is not supported.
- Size dominates the raw relations (analysability ~ lines −0.83; dead_code ~ lines −0.61):
  without the size control analysability vs indentation is −0.75, with it −0.25.
- By language (partial ρ, JS / Python): analysability −0.30 / −0.15, naming −0.20 / −0.49,
  error_handling −0.44 / −0.27, dead_code −0.10 / −0.24, types 0.57 / 0.42.
