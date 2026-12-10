# MI-1 on V4: reviewer-flagged files vs clean files of the same PR

Informative PRs: 154; files 745. Weights from `mi-weights.json` (frozen before V4 labels and scores).

## Primary: index vs current total

- Within-PR concordance (flagged file lower): index 0.577, total 0.598; difference -0.021 (95% CI -0.063 to +0.021, paired bootstrap over PRs).
- **Verdict: inconclusive** (better: lower bound > 0; worse: upper bound < 0; same: CI within ±0.02).

## Amendment 1: MI-2 (fixed weights, chosen after seeing V3; Bonferroni over 2, 97.5% CIs)

- MI-2a: concordance 0.572, minus total -0.025 (97.5% CI -0.079 to +0.030) → **inconclusive**; OR per 10 points 0.759 (0.602–0.958).
- MI-2b: concordance 0.560, minus total -0.037 (97.5% CI -0.083 to +0.009) → **inconclusive**; OR per 10 points 0.739 (0.528–1.034).

## Index on V4's own rule

- flagged ~ index/10 + log(lines) + log(1 + changed): OR per 10 points 0.688 (0.499–0.949) → pass.
- Same model with the total: OR 0.596 (0.403–0.881) → pass.
