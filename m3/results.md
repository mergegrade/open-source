# M3 results: agent vs human PRs

PRs: 200; graded done: 194.

## Primary (TOST)

| Metric | Margin | Pairs | Mean d | 90% CI | 95% CI | Verdict |
|---|---|---|---|---|---|---|
| delta | ±1 | 92 | +0.38 | -0.07 to +0.83 | -0.16 to +0.92 | **equivalent** |
| score | ±5 | 94 | +0.79 | -1.06 to +2.63 | -1.42 to +2.99 | **equivalent** |

## Secondary

### delta
- Repository-level (n=10): mean +0.37, 95% CI -0.45 to +1.20
- Per repository: BerriAI/litellm +0.24, PrefectHQ/prefect +0.96, epam/ketcher +3.31, hashintel/hash -0.30, kody-hq/kody +0.30, microsoft/vscode -0.52, mlflow/mlflow +0.46, mozilla-ai/otari +0.36, opensanctions/opensanctions -0.48, supabase/supabase -0.60
  - without BerriAI/litellm: equivalent, 90% CI -0.10 to +0.89
  - without PrefectHQ/prefect: equivalent, 90% CI -0.19 to +0.80
  - without epam/ketcher: equivalent, 90% CI -0.29 to +0.34
  - without hashintel/hash: equivalent, 90% CI -0.04 to +0.97
  - without kody-hq/kody: equivalent, 90% CI -0.11 to +0.89
  - without microsoft/vscode: equivalent, 90% CI -0.01 to +0.97
  - without mlflow/mlflow: equivalent, 90% CI -0.09 to +0.84
  - without mozilla-ai/otari: equivalent, 90% CI -0.12 to +0.89
  - without opensanctions/opensanctions: equivalent, 90% CI +0.01 to +0.96
  - without supabase/supabase: equivalent, 90% CI +0.01 to +0.99
- without epam/ketcher: n=82, mean +0.02, verdict equivalent
- without mlflow/mlflow: n=87, mean +0.38, verdict equivalent
- Signs: agent higher 49, lower 38, tied 5
- By bot: Copilot +1.28 (n=24), claude[bot] -0.26 (n=40), devin-ai-integration[bot] +0.52 (n=28)

### score
- Repository-level (n=10): mean +0.65, 95% CI -1.77 to +3.07
- Per repository: BerriAI/litellm -2.89, PrefectHQ/prefect +1.82, epam/ketcher +4.21, hashintel/hash -2.17, kody-hq/kody +3.88, microsoft/vscode -2.34, mlflow/mlflow -1.20, mozilla-ai/otari -1.26, opensanctions/opensanctions -0.57, supabase/supabase +7.01
  - without BerriAI/litellm: equivalent, 90% CI -0.74 to +3.09
  - without PrefectHQ/prefect: equivalent, 90% CI -1.30 to +2.62
  - without epam/ketcher: equivalent, 90% CI -1.60 to +2.35
  - without hashintel/hash: equivalent, 90% CI -0.70 to +2.98
  - without kody-hq/kody: equivalent, 90% CI -1.57 to +2.40
  - without microsoft/vscode: equivalent, 90% CI -0.81 to +3.12
  - without mlflow/mlflow: equivalent, 90% CI -1.04 to +2.83
  - without mozilla-ai/otari: equivalent, 90% CI -0.94 to +3.00
  - without opensanctions/opensanctions: equivalent, 90% CI -1.04 to +2.93
  - without supabase/supabase: equivalent, 90% CI -1.91 to +1.99
- without epam/ketcher: n=84, mean +0.38, verdict equivalent
- without mlflow/mlflow: n=89, mean +0.90, verdict equivalent
- Signs: agent higher 51, lower 43, tied 0
- By bot: Copilot +0.51 (n=25), claude[bot] +0.75 (n=40), devin-ai-integration[bot] +1.07 (n=29)

### Tails (delta, counts per side)
- agent: n=96, ≤−2 4, ≤−1 11, ≥+1 22, ≥+2 11
- human: n=95, ≤−2 5, ≤−1 8, ≥+1 13, ≥+2 4

### Grades
- agent: B 6, C 34, D 58
- human: B 6, C 27, D 63

### Left out

- vscode-01 agent: no delta
- vscode-01 human: no delta
- kody-02 agent: no delta
- litellm-03 human: skipped
- mlflow-03 human: skipped
- mlflow-04 agent: skipped
- mlflow-05 human: skipped
- mlflow-07 human: skipped
- mlflow-09 agent: skipped
