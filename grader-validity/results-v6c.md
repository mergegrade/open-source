# V6c results: the length effect is not the file-length criterion; it is in the judged criteria

As preregistered in `V6C-PREREGISTRATION.md` (commit f17eb76, before any per-criterion value was
read for this question). No rescoring: V6's stored per-criterion scores, recombined. Code:
`v6c_analyze.py` → `results-v6c.json`, log `v6c-analyze.log`. Same pairs, bootstrap (2,000, seed
20261215) and models as V6 and V6b.

## All pairs (91 tasks, 2,849 pairs)

| score | concordance (95% CI) | V6 primary: OR per 10 pts (95% CI) | size-matched (CI, 1,480 pairs) | within-task ρ with log(lines) |
|---|---|---|---|---|
| full (production) | 0.612 (0.565–0.662) | 1.21 (0.52–2.82) | 0.582 (0.534–0.633) | −0.24 |
| **no_length** | 0.612 (0.564–0.662) | 1.02 (0.46–2.26) | 0.579 (0.532–0.631) | −0.16 |
| **llm_only** | 0.613 (0.565–0.662) | 1.04 (0.48–2.22) | 0.580 (0.534–0.632) | −0.16 |

Single criteria (descriptive):

| criterion (weight) | concordance (95% CI) | OR per 10 pts (95% CI) | ρ with log(lines) |
|---|---|---|---|
| dead_code (1) | **0.590** (0.553–0.630) | 1.32 (0.98–1.76) | −0.16 |
| comments (1) | **0.574** (0.537–0.613) | 1.14 (0.84–1.56) | 0.10 |
| error_handling (2) | **0.565** (0.523–0.604) | 1.25 (0.87–1.78) | −0.04 |
| analysability (3) | **0.556** (0.511–0.602) | 0.70 (0.46–1.07) | **−0.34** |
| cohesion (3) | **0.551** (0.512–0.592) | 1.32 (0.70–2.49) | **−0.29** |
| naming (2) | **0.537** (0.504–0.571) | 0.86 (0.45–1.67) | 0.07 |
| testability (2) | 0.533 (0.492–0.574) | 0.94 (0.66–1.35) | −0.04 |
| types (2) | 0.527 (0.488–0.566) | 0.82 (0.53–1.26) | 0.05 |
| file_length (1) | 0.519 (0.497–0.544) | 1.18 (0.96–1.46) | **−0.41** |
| unchecked_casts (1) | 0.501 (0.500–0.502) | 0.94 (0.62–1.41) | −0.16 |

Bold concordance: "carries signal" (CI lower bound > 0.50). Bold ρ: "follows length" (< −0.2).

## V6b subsets

`no_length` and `llm_only` give the same verdicts as the full score in subsets 1, 2a, 2b and 3
(signal holds and beyond size in all four; concordance within ±0.01 of the full score). See
`results-v6c.json`.

## Readings (preregistered)

- **The length criterion is not the confound.** `no_length` does not pass the V6 primary test
  (OR CI 0.46–2.26), and dropping it leaves concordance unchanged (0.612).
- **The judged criteria also follow length.** `llm_only` does not pass either (OR CI 0.48–2.22).
  By the preregistered reading, scoring only the changed regions is needed whatever happens to
  `file_length`.

## Also visible (descriptive)

- The `file_length` criterion carries no signal on its own (0.519) and is the one most tied to
  length (ρ −0.41). Dropping it costs nothing in agreement.
- The two heaviest criteria, cohesion and analysability (weight 3 each), carry the weakest signals
  and follow length.
- The strongest single criteria, dead_code (0.590) and comments (0.574), have weight 1. They are
  barely tied to length.
- `unchecked_casts` is constant within task (0.501): it never separates runs.
- A reweighting toward dead_code, comments and error_handling is a candidate. It was not
  preregistered and would need its own test.
