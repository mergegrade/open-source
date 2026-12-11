# V6b results: the GoodCodeBench signal without behaviour failures and without multi-file patches

As preregistered in `V6B-PREREGISTRATION.md` (commit bd670db, before any subset score was read).
No new scoring: V6's scores (`v6-scores.jsonl`). Code: `v6b_analyze.py` → `results-v6b.json`.
Concordance = share of within-task (resolved, unresolved) pairs where the resolved patch's reviewed
file scores higher; 95% CI by bootstrap over tasks (2,000, seed 20261215).

## Results

| subset | tasks | pairs | concordance (95% CI) | best static | size-adjusted OR per 10 pts (95% CI) | size-matched concordance (CI, pairs) |
|---|---|---|---|---|---|---|
| V6, all unresolved (reference) | 91 | 2,849 | 0.612 (0.565–0.662) | 0.549 | 1.21 (0.52–2.82) | 0.581 (0.533–0.632, 1,480) |
| **2a** unresolved for "no substantive improvement" | 71 | 1,167 | **0.644** (0.570–0.714) | 0.564 | **12.5** (2.6–60.3) | 0.581 (0.497–0.676, 528) |
| **2b** unresolved with no behaviour/regression flag | 50 | 726 | **0.679** (0.590–0.769) | 0.591 | 0.77 (0.13–4.50) | **0.615** (0.528–0.701, 291) |
| **3** single-file patches only | 23 | 445 | **0.629** (0.532–0.729) | 0.537 | **62.5** (1.6–2,382) | 0.572 (0.461–0.672, 314) |

Best static = the highest concordance among the Lizard/Pygments deltas and "fewer lines after" on the
same pairs (2a: cc_mean 0.564; 2b: cc_mean 0.591; 3: dup_ratio 0.537).

Single-file patches by category (descriptive): complexity 0.705 (7 tasks), duplication 0.592 (8),
modularity 0.592 (6), API design 0.776 (2).

## Verdicts (preregistered rules)

| subset | signal holds (CI > 0.5 and above best static) | beyond size (logit CI > 1, or size-matched CI > 0.5 with ≥ 100 pairs) |
|---|---|---|
| 2a | **yes** | **yes** (logit) |
| 2b | **yes** | **yes** (size-matched) |
| 3 | **yes** | **yes** (logit) |

By the preregistered reading: the V6 signal is a maintainability signal that V6 diluted with
behaviour failures a file-level grader cannot see (2b), and the length confound in V6 is at least
partly the multi-file moves (3).

## How strong this is

- Concordance rises as the comparison is narrowed to maintainability: 0.61 (all) → 0.64 (rejected for
  no substantive improvement) → 0.68 (rejected without behaviour flags). The static measures stay at
  0.50–0.59 on the same pairs.
- Each "beyond size" verdict rests on one of the two preregistered routes, not both. The logit odds
  ratios for 2a and 3 are very large with very wide intervals: within a task the scores of the runs
  differ by a few points, so "per 10 points" is an extrapolation and the estimates are unstable;
  read them as "positive after adjustment", not as effect sizes. For 2b the logit is flat and the
  verdict comes from size-matched pairs (0.615, CI 0.528–0.701, 291 pairs).
- Not preregistered as a test, but computed with the same code: on all of V6, size-matched pairs give
  0.581 (CI 0.533–0.632, 1,480 pairs), so the ordering survives matching on length and patch size
  there too.
- Subset 3 has 23 tasks (above the 15 minimum, but small); its category split is too thin to read.

## Limits

As V6 (LLM judges without human validation, reviewed file only, research path for 11 languages).
V6b was designed after V6's results were known and on the author's suggestion; the subsets were
fixed and counted before any score in them was read. Three subsets, no multiplicity correction.
