# R3 A results: which automated means the repositories use

Levels: 0 none, 1 formatter / linter / type checker in CI, 2 quality gate (maintainability service or
coverage gate), 3 AI review or AI agent in the pull request flow. A repository has its highest level.

## Rule-based (primary)

| repositories | n | level 0 | level 1 | level 2 | level 3 | below level 2 | level 2 without coverage | no maintainability gate and no AI review |
|---|---|---|---|---|---|---|---|---|
| all 600 | 600 | 223 | 228 | 103 | 46 | 451 (75.2%, 71.6 to 78.5) | 12 | 542 (90.3%) |
| agent instruction file | 251 | 62 | 103 | 45 | 41 | 165 (65.7%, 59.7 to 71.3) | 8 | 202 (80.5%) |
| no agent instruction file | 349 | 161 | 125 | 58 | 5 | 286 (81.9%, 77.6 to 85.6) | 4 | 340 (97.4%) |
| both kinds | 198 | 40 | 82 | 37 | 39 | 122 (61.6%, 54.7 to 68.1) | 6 | 153 (77.3%) |
| agent file only | 53 | 22 | 21 | 8 | 2 | 43 (81.1%, 68.6 to 89.4) | 2 | 49 (92.5%) |
| policy document only | 188 | 55 | 79 | 49 | 5 | 134 (71.3%, 64.4 to 77.3) | 4 | 179 (95.2%) |
| neither | 161 | 106 | 46 | 9 | 0 | 152 (94.4%, 89.7 to 97.0) | 0 | 161 (100.0%) |
| R2: documents carry a maintainability rule | 142 | 36 | 64 | 24 | 18 | 100 (70.4%, 62.5 to 77.3) | 3 | 121 (85.2%) |
| R2: documents carry none | 158 | 45 | 65 | 40 | 8 | 110 (69.6%, 62.1 to 76.3) | 3 | 147 (93.0%) |
| R2 Amendment 1: documents carry a confirmed rule | 136 | 31 | 64 | 23 | 18 | 95 (69.9%, 61.7 to 76.9) | 3 | 115 (84.6%) |
| R2 Amendment 1: documents carry no confirmed rule | 164 | 50 | 65 | 41 | 8 | 115 (70.1%, 62.7 to 76.6) | 3 | 153 (93.3%) |

## After the hand check of every 2a and level 3 hit

| repositories | n | level 0 | level 1 | level 2 | level 3 | below level 2 | level 2 without coverage | no maintainability gate and no AI review |
|---|---|---|---|---|---|---|---|---|
| all 600 | 600 | 224 | 230 | 103 | 43 | 454 (75.7%, 72.1 to 78.9) | 9 | 548 (91.3%) |
| agent instruction file | 251 | 63 | 105 | 45 | 38 | 168 (66.9%, 60.9 to 72.5) | 6 | 207 (82.5%) |
| no agent instruction file | 349 | 161 | 125 | 58 | 5 | 286 (81.9%, 77.6 to 85.6) | 3 | 341 (97.7%) |
| both kinds | 198 | 40 | 84 | 38 | 36 | 124 (62.6%, 55.7 to 69.1) | 6 | 156 (78.8%) |
| agent file only | 53 | 23 | 21 | 7 | 2 | 44 (83.0%, 70.8 to 90.8) | 0 | 51 (96.2%) |
| policy document only | 188 | 55 | 79 | 49 | 5 | 134 (71.3%, 64.4 to 77.3) | 3 | 180 (95.7%) |
| neither | 161 | 106 | 46 | 9 | 0 | 152 (94.4%, 89.7 to 97.0) | 0 | 161 (100.0%) |
| R2: documents carry a maintainability rule | 142 | 36 | 65 | 24 | 17 | 101 (71.1%, 63.2 to 77.9) | 3 | 122 (85.9%) |
| R2: documents carry none | 158 | 45 | 65 | 40 | 8 | 110 (69.6%, 62.1 to 76.3) | 2 | 148 (93.7%) |
| R2 Amendment 1: documents carry a confirmed rule | 136 | 31 | 65 | 23 | 17 | 96 (70.6%, 62.4 to 77.6) | 3 | 116 (85.3%) |
| R2 Amendment 1: documents carry no confirmed rule | 164 | 50 | 65 | 41 | 8 | 115 (70.1%, 62.7 to 76.6) | 2 | 154 (93.9%) |

**Verdict (sample A): none.** The R2 labels did not pass their precision check, so the rows that use them are for reference only; on those labels the answer would be yes (bar: half or more of the repositories whose documents carry a maintainability rule are below level 2).

**Amended verdict (sample A, post hoc, R2-AMENDMENT-1.md):** documents without a quality gate: **yes**, counting only the rules Aside confirmed (same bar).
