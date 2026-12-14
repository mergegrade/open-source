# H22 results: analyzer findings near reviewer maintainability comments

Top-level comments on JS/TS/Python files: {'O': 1412, 'M': 536}. Located: M 496, O 1220. Dropped (label, reason): {('M', 'not_fetched'): 18, ('M', 'ambiguous'): 12, ('M', 'left_side'): 5, ('M', 'parse_error'): 4, ('M', 'no_match'): 1, ('O', 'not_fetched'): 66, ('O', 'ambiguous'): 51, ('O', 'left_side'): 38, ('O', 'parse_error'): 37}.

**Verdict: not shown** (pass: observed share above the null's 97.5th percentile, ≥ 100 M comments).

| comments | n | hit share | null mean | null 97.5% | one-sided p |
|---|---|---|---|---|---|
| **M, ±3 (primary)** | 496 | 6.0% | 4.5% | 6.5% | 0.064 |
| O, ±3 | 1220 | 4.4% | 5.3% | 6.6% | 0.929 |
| M, first 15 findings, ±3 | 496 | 5.2% | 3.8% | 5.4% | 0.051 |
| M, ±0 | 496 | 2.8% | 0.7% | 1.4% | 0.001 |
| M, ±10 | 496 | 12.1% | 11.8% | 14.3% | 0.422 |
| M, spans ±3 | 496 | 15.7% | 14.7% | 17.1% | 0.218 |
| M JS/TS, ±3 | 196 | 11.2% | 6.5% | 10.2% | 0.006 |
| M Python, ±3 | 300 | 2.7% | 3.2% | 5.3% | 0.749 |

- M comments on files with at least one finding: 351 of 496; hit share among them 8.5%.
- Rule of the nearest finding for M hits (±3): {'@typescript-eslint/no-explicit-any': 12, 'max-lines-per-function': 5, '@typescript-eslint/no-unused-vars': 4, 'sonarjs/cognitive-complexity': 3, 'ANN401': 2, 'PGH003': 2, 'cognitive-complexity': 2}.
- Median findings per file version (M comments): 2; median file lines 496.
