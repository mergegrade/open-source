# SIZE results: taking file length out of the score makes it agree less with the experts

As preregistered in `SIZE-PREREGISTRATION.md` (commit 9c5d92d, before any slope was fitted). No new
scoring, US$0. Code: `size_adjust.py` → `results-size.json`. The raw scores reproduced earlier results
first: V6 0.612, V4 0.598, E1 +1.49.

**Decision by the preregistered rule: leave the score as it is.**

## The length slope (reference files, labels not read)

| route | files | points per doubling of length |
|---|---|---|
| product (TS/JS, Python) | 1,858 | −3.9 |
| research (other languages) | 535 | −4.1 |

## Tests (linear adjustment, the preregistered form)

| test | raw | adjusted | difference (95% CI) | reading |
|---|---|---|---|---|
| X: expert ratings, V3, 304 Java files | 0.922 | 0.821 | **−0.101 (−0.130 to −0.072)** | **worse** |
| R: reviewer flags, V4, 154 pull requests | 0.598 | 0.550 | −0.047 (−0.101 to +0.004) | unclear |
| G: approved patches, V6, 91 tasks | 0.612 | 0.595 | −0.018 (−0.038 to +0.002) | unclear |
| S: gain from E1's mechanical split | +1.49 | −1.57 | 90% CI −1.97 to −1.16 | outside ±1 |
| L: within-task ρ with length, V6 | −0.24 | +0.11 | | not below 0.10 |

"Removes length" fails on both S and L: the adjustment overshoots, so splitting a file now costs points
and longer versions of a file score slightly higher.

## Descriptive

- **Percentile form** (rank among 100 reference files of similar length): X −0.067 (−0.088 to −0.045),
  R −0.036 (−0.090 to +0.017), G −0.021 (−0.045 to +0.001), ρ +0.04, split −6.8 points on its own
  0–100 scale. No test improves.
- **V6 size-matched pairs:** 0.581 raw, 0.582 adjusted. Unchanged, as expected.
- **T2, cleanup minus split:** +0.08 raw, +2.80 adjusted (2.21 to 3.36). The adjustment does separate
  the two, but the product already does this with group scoring (M5, +1.54) without changing other scores.

## What this means

- **Much of the length effect carries information on the expert data.** The experts also rate long files
  lower, so removing length removes part of what they agree on. This cannot tell whether long files
  really are harder to maintain or whether experts share the bias.
- **The slope between files is larger than the effect of shortening one file.** The adjustment moved the
  split by about −3.1 points while the split's actual gain was +1.5.
- **A weaker correction was not tried.** About half the slope would cancel the split, but choosing it now
  would be tuning to this result. It would need a new preregistration and fresh data.
- The main V6 question, whether the score separates approved patches beyond size, is untouched. A
  straight-line length term cannot change it (see the preregistration).

## Limits

The data had all been seen in earlier experiments. V3's result is Java only, and its raw concordance here
is over all pairs, not V3's same-size 0.797.
