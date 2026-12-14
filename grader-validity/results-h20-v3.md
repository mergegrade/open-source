# H20 results, V3 part: cognitive complexity and expert ratings (Java)

PMD status: {'ok': 304}. Files in the model: 304.

## Primary

- expert ~ log(lines) + score + log(1 + cc_max), ordinal logit: coefficient -1.068 per log-unit (95% CI -1.440 to -0.695), LR p = 2.7e-09; score coefficient with it 0.112 (p 9.8e-06).
- **V3 criterion: criterion met** (p < .01 and negative).

## Secondary (no verdict)

- log(1 + cc_excess) instead: coefficient -0.908 per log-unit (95% CI -1.253 to -0.563), LR p = 1.2e-09; score coefficient with it 0.144 (p 2.1e-09).
- log(1 + cc_total) instead: coefficient -0.736 per log-unit (95% CI -1.046 to -0.426), LR p = 9.6e-07; score coefficient with it 0.127 (p 4.2e-07).
- Current-engine scores (304 files): coefficient -1.195 per log-unit (95% CI -1.554 to -0.836), LR p = 1.6e-12; score coefficient with it 0.093 (p 0.00012).
- Same-size concordance of −cc_max: 0.794; score: 0.797.
- Spearman cc_max with score -0.823, with lines 0.764; median cc_max 3.
