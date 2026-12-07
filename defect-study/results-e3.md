# E3: behaviour change without a test change

Bug rate, flagged: 14/211 (6.6%); not flagged: 78/426 (18.3%).

Logistic (log size, log files, insider, repository): OR 0.79 (0.36–1.77), p 0.573, n 526, bugs 92.

Preregistered reading: stop (OR below 1.2).

Labels: `labels-issue.csv`, the preregistered fallback (2026-12-07). The LLM labels (`labels.csv`,
then `labels-rejudge.csv`) failed the 85% check (Aside 4/6 overturned, then 30/40). Here a candidate is
`bug` only when its fix links to an issue labelled bug/regression/defect/crash (directly or through a
pull request that closes it): 123 of 655 pairs, 92 bug pull requests, below G1's target of 150.
Limit: an issue label shows the fix is a real defect fix, not that this pull request's lines caused it.
Earlier runs for comparison: LLM labels OR 0.77 (0.44–1.35); re-judged labels OR 0.77 (0.37–1.61).
All three agree: no sign that flagged pull requests induce more bugs.
