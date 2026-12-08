# X1 pilot: results

54 runs (54 without harness error). Descriptive only: the pilot sets up the main experiment and gives no verdict.

Ratio messy / clean of each measure's geometric mean, averaged over tasks (95% t-interval over tasks). **Above 1 means the agent spent more on the messy version.**

| Measure | Tasks | Ratio (95% CI) | Within-cell SD (log) |
|---|---:|---|---:|
| inputTokens | 9 | 0.952 (0.818–1.107) | 0.194 |
| outputTokens | 9 | 1.120 (0.866–1.449) | 0.147 |
| turns | 9 | 1.053 (0.828–1.340) | 0.114 |
| reads | 9 | 0.845 (0.770–0.927) | 0.149 |
| revisits | 9 | 0.902 (0.793–1.027) | 0.094 |
| edits | 9 | 1.177 (0.771–1.799) | 0.108 |
| editedLines | 9 | 1.293 (0.836–1.998) | 0.160 |
| durationMs | 9 | 1.056 (0.874–1.276) | 0.142 |

| Task | Clean passed | Messy passed |
|---|---:|---:|
| A1 | 3/3 | 3/3 |
| A2 | 3/3 | 3/3 |
| A3 | 3/3 | 3/3 |
| B1 | 3/3 | 3/3 |
| B2 | 3/3 | 3/3 |
| B3 | 3/3 | 3/3 |
| C1 | 3/3 | 3/3 |
| C2 | 3/3 | 3/3 |
| C3 | 3/3 | 3/3 |

Gates: harness errors 0.0% (needs < 10%), tasks no run passed: none. **Go for the main experiment.**
