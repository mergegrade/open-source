# R1 results: how common the documents are

Sample: 600 valid repositories in the preregistered order.

## Verdict

| | repositories | share | Wilson 95% |
|---|---|---|---|
| agent instruction file (root) | 251 / 600 | 41.8% | 38.0% to 45.8% |
| policy document (root) | 386 / 600 | 64.3% | 60.4% to 68.1% |

- Agent instruction files common (25% or more, lower bound 20% or more): **yes**
- Policy documents common (lower bound 50% or more): **yes**
- Gate to stage 2 (60 or more repositories with a root agent file): **passed**

## Agent instruction files by class (root scope)

| | repositories | share | Wilson 95% |
|---|---|---|---|
| agents_md | 206 / 600 | 34.3% | 30.6% to 38.2% |
| claude_md | 132 / 600 | 22.0% | 18.9% to 25.5% |
| cursor | 22 / 600 | 3.7% | 2.4% to 5.5% |
| copilot | 31 / 600 | 5.2% | 3.7% to 7.2% |
| gemini | 13 / 600 | 2.2% | 1.3% to 3.7% |
| windsurf | 2 / 600 | 0.3% | 0.1% to 1.2% |
| cline_roo | 0 / 600 | 0.0% | 0.0% to 0.6% |
| junie | 2 / 600 | 0.3% | 0.1% to 1.2% |
| kiro | 1 / 600 | 0.2% | 0.0% to 0.9% |
| agent instruction file (root or nested) | 266 / 600 | 44.3% | 40.4% to 48.3% |

## Policy documents by class (root scope)

| | repositories | share | Wilson 95% |
|---|---|---|---|
| contributing | 353 / 600 | 58.8% | 54.9% to 62.7% |
| style_guide | 8 / 600 | 1.3% | 0.7% to 2.6% |
| ai_policy | 6 / 600 | 1.0% | 0.5% to 2.2% |
| pr_template | 228 / 600 | 38.0% | 34.2% to 41.9% |
| policy document without PR templates | 355 / 600 | 59.2% | 55.2% to 63.0% |

## Combination

| | repositories | share | Wilson 95% |
|---|---|---|---|
| both | 198 / 600 | 33.0% | 29.4% to 36.9% |
| agent file only | 53 / 600 | 8.8% | 6.8% to 11.4% |
| policy document only | 188 / 600 | 31.3% | 27.8% to 35.2% |
| neither | 161 / 600 | 26.8% | 23.4% to 30.5% |

## Agent instruction file by language and stars

| | repositories | share | Wilson 95% |
|---|---|---|---|
| TypeScript | 129 / 223 | 57.8% | 51.3% to 64.1% |
| JavaScript | 27 / 102 | 26.5% | 18.9% to 35.8% |
| Python | 95 / 275 | 34.5% | 29.2% to 40.3% |
| 2,000 to 4,999 | 107 / 298 | 35.9% | 30.7% to 41.5% |
| 5,000 to 19,999 | 115 / 248 | 46.4% | 40.3% to 52.6% |
| 20,000 and more | 29 / 54 | 53.7% | 40.6% to 66.3% |

## Other

| | repositories | share | Wilson 95% |
|---|---|---|---|
| contributing guide names AI tools | 117 / 353 | 33.1% | 28.4% to 38.2% |

- Root agent files read: 511; median 47 non-blank lines, 3723 bytes; 91 under 10 lines; 38 symlinks.
- Month the first root agent file was added, by repository: 2025-03: 3, 2025-04: 3, 2025-05: 2, 2025-06: 6, 2025-07: 6, 2025-08: 11, 2025-09: 10, 2025-10: 9, 2025-11: 4, 2025-12: 3, 2026-01: 18, 2026-02: 16, 2026-03: 23, 2026-04: 19, 2026-05: 13, 2026-06: 18, 2026-07: 9, 2026-08: 10, 2026-09: 18, 2026-10: 23, 2026-11: 11, 2026-12: 10, before_2025: 6.
