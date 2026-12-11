# W6 on V4: V6-set criterion weights vs production weights

Informative PRs 154, files 745. Production score recomputed from stored criteria: max difference from the stored score 0.05 points.

Flagged file lower = concordance. OR per 10 points from flagged ~ score/10 + log(lines) + log1p(changed), conditional on PR.

| weights | within-PR concordance | OR per 10 pts (95% CI) | minus production (95% CI) | reading |
|---|---|---|---|---|
| production | 0.598 | 0.597 (0.404–0.883) | — | — |
| W6 | 0.566 | 0.718 (0.485–1.061) | -0.032 (-0.056 to -0.006) | worse |
| W6_llm | 0.562 | 0.747 (0.516–1.081) | -0.036 (-0.064 to -0.008) | worse |
| equal_llm | 0.563 | 0.693 (0.471–1.019) | -0.034 (-0.064 to -0.007) | worse |

W6 shares: cohesion 11.2%, analysability 12.3%, naming 8.1%, error_handling 14.4%, types 6.0%, testability 7.4%, comments 16.4%, dead_code 19.9%, file_length 4.2%, unchecked_casts 0.2%.

Primary: W6. Others descriptive (no verdict).
