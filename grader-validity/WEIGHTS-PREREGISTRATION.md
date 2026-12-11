# W6: do criterion weights set from V6 beat the production weights elsewhere? (preregistration)

Written 2026-12-12 KST. The user chose this step on 2026-12-12 08:29 KST (decision card "가중치 재조정
검증"). No rescoring: every score below is already stored. Code: `weights_test.py`.

## Why

V6c found the criteria that carry the GoodCodeBench signal (dead_code 0.590, comments 0.574,
error_handling 0.565) have the lowest production weights (1, 1, 2), while the heaviest (cohesion and
analysability, 3 each) are weaker there and follow file length most. V6d found scoring only the
changed code is not better. So the next engine question is how the criteria are mixed.

Known before writing, and why weights cannot be chosen and tested on the same data:

- V6: every criterion's concordance has been read (V6c). V6 can set weights; it cannot test them.
- V3 (Java experts): MI-1 weights were fitted on V3 (analysability 63%, comments 22%; cohesion,
  naming and types 0). V3's per-criterion pattern has been read.
- V4 (real reviewer flags, TypeScript/JavaScript/Python): only the total and the MI indexes were
  tested (MI-1 0.577 vs total 0.598, inconclusive). **No per-criterion result of V4 has been
  computed or read.** V4 is the held-out test.
- The two fitted sources already disagree on analysability (V3: the strongest; V6: middling and the
  most length-tied). A rule that wins on V6 may not travel.

## Weights (fixed now, from V6 only)

| id | rule | role |
|---|---|---|
| production | cohesion 3, analysability 3, naming 2, error_handling 2, types 2, testability 2, comments 1, dead_code 1, file_length 1, unchecked_casts 1 | reference |
| **W6** | each of the ten criteria weighted by its V6c all-pairs concordance minus 0.5, floored at 0 (`results-v6c.json`; dead_code .090, comments .074, error_handling .065, analysability .056, cohesion .051, naming .037, testability .033, types .027, file_length .019, unchecked_casts .001) | **primary** |
| W6_llm | W6 without the two machine criteria | descriptive |
| equal_llm | the eight judged criteria, equal weights (no data used) | descriptive |

Each is mapped to 0-100 as the engine does: `(weighted mean − 1) / 4 × 100`.

## Tests

1. **Primary, V4** (`V4_LABELS=v4-labels-final.jsonl python weights_test.py v4`): within-PR
   concordance (flagged file scores lower) of W6 minus production, paired bootstrap over PRs (2,000,
   seed 20261212). Readings as MI-1 on V4: **better** if the 95% CI lower bound > 0; **worse** if the
   upper bound < 0; **same** if the CI lies within ±0.02; otherwise inconclusive. Also reported: OR
   per 10 points with size controls (V4's model). Setup check: the production weights recomputed
   from stored criteria must match the stored V4 score (max difference ≤ 0.1 points, rounding).
2. **Secondary, V3** (Mac, labels not committed; `python weights_test.py v3 <data-v3>`): same-size
   concordance (pairs within project and lines quartile) of W6 minus production, bootstrap of files
   within project. V3 is not independent of MI-1's reading but W6 was not set on it.

## Decision (fixed now)

- Propose changing the product weights to W6 (as a separate, mock-up-first change and a new rubric
  version) only if V4 reads **better** and the V3 difference point estimate is ≥ −0.02.
- V4 **same** or **inconclusive**: keep the production weights; record that V6's per-criterion
  pattern did not transfer.
- V4 **worse**: keep the production weights; the V6 pattern is specific to V6.
- The descriptive candidates never trigger a change.

Every candidate is reported whatever it shows. Output: `results-weights-v4.md`,
`results-weights-v3.md`.
