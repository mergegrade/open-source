# H19 results: change history and reviewer flags

PRs by merge kind: {'squash': 147, 'merge': 7}. Informative PRs analysed: 154; files: 745 (flagged 188, clean 557).
Commits in the 180 days before the base: median 3, mean 7.8, zero for 171 files (61 added by the PR).

## Primary

1. History term log(1 + commits in 180 days) added to score/10 + log(lines) + log(1 + changed) + new: coefficient +0.388 (SE 0.201), LR 3.76, p = 0.052.
2. Leave-one-PR-out within-PR concordance: with history 0.766, without 0.768, difference -0.001 (95% CI -0.021 to +0.019).

**Verdict: not supported** (pass: LR p < .01 with a positive coefficient, and the concordance difference's lower bound > 0).

## Secondary (no verdict)

- Full model against the raw score: 0.766 vs 0.598, difference +0.169 (+0.092 to +0.244).
- History alone (flagged file has more commits than a clean file of the same PR): 0.545.
- Score's OR per 10 points: without history 0.592 (0.400–0.877), with history 0.599 (0.403–0.889).
- Spearman of commits in 180 days with score -0.46, lines +0.61, changed lines -0.09.

| variant | PRs / files | coefficient (SE) | LR p | concordance with vs without | difference (95% CI) | would read as |
|---|---|---|---|---|---|---|
| authors, 180 days | 154 / 745 | +0.482 (0.257) | 0.058 | 0.769 vs 0.768 | +0.001 (-0.016 to +0.019) | not supported |
| churn, 180 days | 154 / 745 | +0.070 (0.090) | 0.44 | 0.769 vs 0.768 | +0.001 (-0.008 to +0.011) | not supported |
| commits, 90 days | 154 / 745 | +0.360 (0.212) | 0.088 | 0.772 vs 0.768 | +0.004 (-0.017 to +0.024) | not supported |
| commits, 365 days | 154 / 745 | +0.361 (0.188) | 0.053 | 0.768 vs 0.768 | +0.000 (-0.018 to +0.020) | not supported |
| hotspot flag | 154 / 745 | +0.581 (0.306) | 0.056 | 0.776 vs 0.768 | +0.008 (-0.007 to +0.023) | not supported |
| no size terms | 154 / 745 | +0.149 (0.143) | 0.3 | 0.630 vs 0.635 | -0.005 (-0.027 to +0.015) | not supported |
| JS/TS only | 98 / 515 | +0.616 (0.256) | 0.014 | 0.757 vs 0.760 | -0.004 (-0.033 to +0.026) | no verdict (only 98 informative PRs, below 100) |
| Python only | 56 / 229 | -0.015 (0.363) | 0.97 | 0.762 vs 0.772 | -0.010 (-0.026 to +0.000) | no verdict (only 56 informative PRs, below 100) |
| without files the PR adds | 132 / 633 | +0.349 (0.214) | 0.1 | 0.776 vs 0.773 | +0.003 (-0.018 to +0.024) | not supported |
| without modified files missing at the base | 151 / 733 | +0.383 (0.201) | 0.055 | 0.766 vs 0.768 | -0.001 (-0.020 to +0.018) | not supported |
| without PRs whose base is over 60 days old | 151 / 733 | +0.399 (0.201) | 0.046 | 0.765 vs 0.764 | +0.001 (-0.020 to +0.022) | not supported |
## Notes (written after the run)

- The collector was fixed twice before any analysis, both in commit 037f9ff: the first version found
  no merge commit for merge-commit PRs (git applies `--first-parent` before `--ancestry-path`) and
  would have dropped 7 storybook PRs; the rule in the preregistration (the oldest commit on the
  default branch's first-parent line that contains the reference commit) is now computed by
  intersecting the two sets. Two clones whose shallow boundary git could not move were cloned again.
  No PR is dropped.
- The secondary line "full model against the raw score" (+0.169) is not evidence for history: the
  model without history reaches 0.768 as well. The gain comes from the size terms, mostly lines
  changed in the PR (reviewers comment where the PR changes more), which V4 already named as a
  confound. With no size terms the two models are at 0.630 and 0.635.
- The history coefficient is positive in every variant but Python, with p between .05 and .10 for
  commits, authors and the hotspot flag: a weak association at most, and no gain in ranking.
