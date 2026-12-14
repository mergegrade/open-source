# H20 results, V4 part: cognitive complexity and reviewer flags

V4 analysis set: 745 files in 154 PRs. Measure status: {'ok': 735, 'parse_error': 10}. Informative after drops: 152 PRs, 729 files (flagged 186, clean 543).

## Primary

- flagged ~ score/10 + log(lines) + log(1 + changed) + log(1 + cc_max), conditional logit by PR: OR per log-unit 1.215 (95% CI 0.914–1.614), LR p = 0.18; score OR/10 pts with it 0.680 (p 0.082).
- **V4 criterion: criterion not met** (p < .01 and positive). H20 passes only if the V3 criterion (Mac) also holds.

## Secondary (no verdict)

- log(1 + cc_excess) instead: OR per log-unit 1.011 (95% CI 0.851–1.203), LR p = 0.9; score OR/10 pts with it 0.605 (p 0.018).
- log(1 + cc_total) instead: OR per log-unit 1.193 (95% CI 0.908–1.568), LR p = 0.2; score OR/10 pts with it 0.680 (p 0.084).
- Within-PR concordance, flagged file more complex (cc_max): 0.588; score: 0.598.
- Spearman cc_max with score -0.701, with log(lines) 0.638.
- cc_max median flagged 12, clean 8; files with cc_max > 15: flagged 44.6%, clean 33.3%.

| language | informative PRs | log(1 + cc_max) added |
|---|---|---|
| JS/TS | 96 | OR per log-unit 1.170 (95% CI 0.835–1.638), LR p = 0.36; score OR/10 pts with it 0.674 (p 0.11) |
| Python | 56 | OR per log-unit 1.322 (95% CI 0.756–2.313), LR p = 0.32; score OR/10 pts with it 0.654 (p 0.44) |
