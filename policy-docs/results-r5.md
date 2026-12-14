# R5 results: do the documents' maintainability rules change the agent's code?

Verdict: **none**.

- Tasks 30, runs 60, complete pairs 30 (needs 20).
- Confirmed violations (both labellers): with the rules 4, without 7 (needs 15 without).
- Reduction 42.9% (95% interval -100.0% to 87.5%; bar 30.0% with the lower bound above 0).
- Leaving one repository out, the smallest reduction is 20.0% (without actualbudget/actual).
- Tests pass: with 100.0%, without 100.0%, difference 0.0% (bar: not below -5.0%).
- Tasks with fewer violations with the rules 4, the same 24, more 2.

## By repository

| Repository | Pairs | With | Without | Reduction |
|---|---|---|---|---|
| Hufe921/canvas-editor | 5 | 2 | 0 | n/a |
| actualbudget/actual | 5 | 0 | 2 | 100.0% |
| betaflight/betaflight-app | 5 | 0 | 0 | n/a |
| chthollyphile/folia-major | 5 | 0 | 0 | n/a |
| coleam00/Archon | 5 | 1 | 2 | 50.0% |
| firebase/firebase-tools | 5 | 1 | 3 | 66.7% |

## Secondary (descriptive)

| Count | With | Without | Reduction | 95% interval |
|---|---|---|---|---|
| Either labeller | 9 | 17 | 47.1% | 11.1% to 73.3% |
| Claude Code alone | 6 | 11 | 45.5% | -10.0% to 77.8% |
| Aside alone | 7 | 13 | 46.2% | -12.5% to 78.6% |

| Per run (mean) | With | Without |
|---|---|---|
| Type check passes (share) | 1.000 | 1.000 |
| List price (US$) | 0.251 | 0.231 |
| Output tokens | 5946 | 5612 |
| Seconds | 51 | 49 |
| Added lines | 53.0 | 55.0 |
| MergeGrade score of changed files | 66.9 | 66.8 |
- Line patterns, with the rules: 0 matches in 1503 added code lines (0.00 per 1,000).
- Line patterns, without the rules: 0 matches in 1563 added code lines (0.00 per 1,000).

## Labellers

- Cells (diff × rule) 1306: both 11, Claude Code only 6, Aside only 9, neither 1280.
- Positive agreement 59.5%, kappa 0.59.
