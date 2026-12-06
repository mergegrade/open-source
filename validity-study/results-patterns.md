# Exception-handling patterns and fixes (H4): results

1610 files; 218 have at least one handler. Odds ratio of a fix in the 90 days after 2026-06-01, holding log lines, log prior-90-day commits and the repository. **Above 1 means files with the pattern get fixed more.** Named before analysis; M2b's error_handling criterion is the comparison.

| Pattern | Files | With pattern | Odds ratio (95% CI) | p |
|---|---:|---:|---|---:|
| Any empty or comment-only handler | 1610 | 61 | 0.85 (0.37–1.94) | 0.695 |
| Swallowing handlers (log1p of empty + log-only) | 1610 | 78 | 0.91 (0.36–2.30) | 0.843 |
| Python: bare or broad except (log1p) | 578 | 40 | 1.40 (0.55–3.60) | 0.479 |

Any empty handler, also holding the error_handling score (1610 files): 0.74 (0.32–1.72), p 0.482. If the pattern keeps its effect here, the rule sees something the judgment misses.
