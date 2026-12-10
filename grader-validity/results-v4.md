# V4 results: files reviewers flag for maintainability

Informative PRs (≥1 flagged and ≥1 clean scored file): 154; files: 745 (flagged 188, clean 557).

## Primary

- Conditional logistic (strata = PR), flagged ~ score/10 + log(lines) + log(1 + changed lines): OR per 10 points 0.596 (95% CI 0.403 to 0.881), p = 0.0095.
- **Verdict: pass** (pass: OR ≤ 0.80 and upper bound < 1; no effect: CI within 0.90–1.11; needs ≥ 100 informative PRs).

## Secondary

- Without size terms: OR per 10 points 0.678 (0.550–0.836).
- Mean of the 8 LLM criteria instead of the total: OR per 1 point 0.400 (0.152–1.047).
- log(lines) in the primary model: OR 0.744 (0.554–1.000).
- Within-PR concordance (flagged file scores lower than a clean file of the same PR): 0.598.

| language | informative PRs | OR per 10 points (95% CI) |
|---|---|---|
| JS/TS | 98 | 0.608 (0.394–0.937) |
| Python | 56 | 0.515 (0.199–1.329) |
