# X1 main experiment: results

480 trials (480 attempts; 0 trials re-run after a harness error), 0 still with a harness error (left out). Preregistered in PREREGISTRATION.md (Amendment 1).

Ratio **clean / messy** (better-scored over worse-scored version) of each measure, from a linear mixed model on the log measure with side as the fixed effect and task as a random effect (random intercept; REML; 95% CI with t on tasks − 1 df). **Below 1 means the agent spent less on the better-scored version.**

| Measure | Runs | Tasks | Ratio clean/messy (95% CI) | Between-task SD (log) | Residual SD (log) |
|---|---:|---:|---|---:|---:|
| ★ inputTokens | 480 | 48 | 1.014 (0.976–1.053) | 0.209 | 0.207 |
| outputTokens | 480 | 48 | 0.964 (0.937–0.992) | 0.372 | 0.156 |
| turns | 480 | 48 | 1.021 (0.996–1.047) | 0.243 | 0.137 |
| reads | 480 | 48 | 1.002 (0.955–1.050) | 0.313 | 0.259 |
| revisits | 480 | 48 | 0.998 (0.981–1.016) | 0.023 | 0.094 |
| edits | 480 | 48 | 1.038 (1.005–1.072) | 0.376 | 0.177 |
| editedLines | 480 | 48 | 0.841 (0.798–0.886) | 0.559 | 0.284 |
| durationMs | 480 | 48 | 0.975 (0.947–1.004) | 0.162 | 0.160 |

**Verdict (preregistered rule on input tokens): inconclusive.** Rule: ratio ≤ 0.95 with upper bound < 1 → agents spend less on better-scored code; upper bound ≤ 1.02 and lower bound ≥ 0.95 → no meaningful effect; otherwise inconclusive.

Pass rate (hidden test and type check): clean 240/240, messy 239/240.

## Sensitivity and secondary splits (not used for the verdict)

| Model | Runs | Tasks | Input tokens clean/messy (95% CI) | Clean passed | Messy passed |
|---|---:|---:|---|---:|---:|
| Sensitivity: random side slope per task (1 + clean \| task) | 480 | 48 | 1.014 (0.975–1.054) | | |
| Direction: degrade | 240 | 24 | 1.010 (0.952–1.071) | 120/120 | 119/120 |
| Direction: refactor | 240 | 24 | 1.018 (0.966–1.072) | 120/120 | 120/120 |

| Pair | Runs | Tasks | Input tokens clean/messy (95% CI) |
|---|---:|---:|---|
| D | 40 | 4 | 1.105 (0.872–1.401) |
| E | 40 | 4 | 0.864 (0.685–1.091) |
| F | 40 | 4 | 1.100 (0.854–1.415) |
| G | 40 | 4 | 0.971 (0.858–1.100) |
| H | 40 | 4 | 0.994 (0.818–1.209) |
| I | 40 | 4 | 1.044 (0.812–1.343) |
| J | 40 | 4 | 0.956 (0.845–1.082) |
| K | 40 | 4 | 0.996 (0.793–1.251) |
| L | 40 | 4 | 0.996 (0.861–1.152) |
| M | 40 | 4 | 1.056 (0.826–1.350) |
| N | 40 | 4 | 1.054 (0.853–1.304) |
| O | 40 | 4 | 1.052 (0.871–1.271) |
