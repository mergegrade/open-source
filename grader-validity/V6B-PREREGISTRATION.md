# V6b: is the GoodCodeBench signal maintainability, or behaviour and file length? (preregistration)

Written 2026-12-11 KST, **after** the V6 results (`results-v6.md`) were seen, and before any score
was looked at in the subsets below. This is a follow-up suggested by the benchmark's author
(Peiyang Liu, email of 2026-12-11 20:29 KST, in reply to our V6 results) and chosen by the user
(2026-12-11 21:19 KST: the author's suggestions 2 and 3). No new scoring: it reuses
`v6-scores.jsonl` and `v6-runs.csv` unchanged. The task and pair counts below were computed from
labels and patch headers only (`v6b_counts.py`), without reading any score.

## Why

V6 found that within a task the approved patch scores higher in 61.2% of (resolved, unresolved)
pairs, but the preregistered model adjusting for file length and patch size was inconclusive. The
author pointed to two reasons a single-file maintainability grader may be measured against the
wrong thing:

- **Most rejections are about behaviour, not maintainability.** 512 of 652 unresolved runs with a
  patch were flagged by at least one judge for `behavior_preserved == false` or
  `no_regression == false` (an untested edge case broken, a call site missed). A file-level
  maintainability score has little basis to see that.
- **Multi-file patches shrink the reviewed file by moving code elsewhere.** 983 of 1,258 patches
  touch several files. Moving logic out shortens the reviewed file, which the score rewards, even
  when the move is incomplete; the rest of the patch is invisible to a single-file grader. This may
  drive the length confound.

## Subsets (fixed now)

Resolved = all three judges `passed` (as in V6). Every comparison is within task, between resolved
runs and the unresolved runs kept by the subset. Only runs whose after file was scored count.

| id | rule | tasks with ≥1 pair | pairs |
|---|---|---|---|
| V6 (reference) | all unresolved | 91 | 2,849 |
| **2a** | unresolved runs where at least one judge set `substantive_improvement == false` | 71 | 1,167 |
| **2b** | unresolved runs where no judge set `behavior_preserved == false` or `no_regression == false` | 50 | 726 |
| **3** | resolved and unresolved runs whose patch touches exactly one file (count of distinct `diff --git a/<path>` headers) | 23 | 445 |

Subset 3 by category (descriptive only, too few for a verdict): duplication 8 tasks / 185 pairs,
complexity 7 / 100, modularity 6 / 131, API design 2 / 29.

## Measures for each subset

1. **Concordance** (primary): share of within-task (resolved, unresolved) pairs where the resolved
   run's reviewed file scores higher after the patch, ties ½; 95% CI by bootstrap over tasks, 2,000
   resamples, seed 20261215 (as V6).
2. **Static baseline:** the same concordance for each Lizard/Pygments delta (lower = better; only
   `axis3.included`), and for "fewer lines after". The best of these on the subset is the bar.
3. **Size-adjusted model:** conditional logit by task on the subset's informative tasks,
   `resolved ~ after/10 + log(after_lines) + log1p(changed_lines_in_reviewed_file)` (V6's model).
4. **Size-matched pairs:** concordance over the pairs whose after files differ in length by at most
   10% (|after_lines difference| ≤ 0.1 × the larger) and whose reviewed-file changed lines differ by
   at most a factor of 2 (or both ≤ 10 lines). Bootstrap as in 1. Reported with its pair count.

## Verdicts (fixed now)

For each of 2a, 2b and 3:

- **Signal holds:** concordance CI lower bound > 0.50 **and** concordance above the best static
  measure on the same pairs.
- **Beyond size:** the conditional-logit odds ratio per 10 points has a 95% CI lower bound > 1,
  **or** the size-matched concordance has a CI lower bound > 0.50 with at least 100 pairs.
- Otherwise the subset is "not shown". A subset with fewer than 15 informative tasks gets no verdict.

Reading, decided now:

- If 2b holds and is beyond size, the V6 signal is a maintainability signal that V6 diluted with
  behaviour failures a file-level grader cannot see.
- If 3 holds and is beyond size, the length confound in V6 came from multi-file moves, not from the
  score rewarding short files as such.
- If 2b and 3 hold but neither is beyond size, the score's agreement with the judges cannot be told
  apart from file length even where behaviour and code moves are removed: the claim stays as in V6.
- If 2b or 3 does not hold, that is reported as a limit of the 61% result.

Three subsets are tested; no correction is applied, and each verdict is read on its own. Every
result is reported, whatever it shows.

## Data and licences

As in V6: patches, source files and per-run verdicts stay outside the repository; the analysis
reads them from the data folder. Committed: this file, `v6b_counts.py`, `v6b_analyze.py`, and
aggregate results.

## Amendment 1 (2026-12-11 21:25 KST, before any score in subset 1 was read)

The user asked to add the author's first suggestion so that all three can be compared.

| id | rule | tasks with ≥1 pair | pairs |
|---|---|---|---|
| **1** | unresolved runs with `votes_3j == 0` (all three judges rejected), against resolved (3 of 3) | 69 | 1,003 |

(The author counted 69 tasks and 1,007 pairs over all patched runs; 1,003 are the pairs whose after file
was scored.) Measures and verdict rules are the same as for 2a, 2b and 3.

Overlaps, descriptive only (no verdict): 1 ∩ 2b (unanimous rejection without behaviour flags) has
19 tasks and 177 pairs; 1 ∩ 2b ∩ 3 has 1 task and 12 pairs, too few to report beyond the count.
