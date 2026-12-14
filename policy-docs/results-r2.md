# R2 results: do the documents carry maintainability rules

Documents: 545 unique; labelled 538, failed 7, not run 0. Quotes dropped as not in the text: 38. Texts cut at 48,000 characters: 2. List price US$14.35.

| repositories with at least one maintainability rule in | repositories | share | Wilson 95% |
|---|---|---|---|
| agent instruction files (group A, primary) | 97 / 149 | 65.1% | 57.2% to 72.3% |
| contributing guide (group A) | 40 / 110 | 36.4% | 28.0% to 45.7% |
| contributing guide (group P) | 32 / 149 | 21.5% | 15.6% to 28.7% |
| contributing guide (both groups) | 72 / 259 | 27.8% | 22.7% to 33.5% |
| style guide (both groups) | 5 / 6 | 83.3% | 43.6% to 97.0% |

**Verdict: none.** The precision check did not pass, so by the preregistration the labeller's result is not used; the shares above are for reference only (bar: 50% or more, lower bound 40% or more).

- Precision check: Aside called 32 of 40 quoted rules maintainability (80.0%); bar 85%: not passed.
- Recall check: 0 of 20 documents without a rule hold a clear one.

## Rules per document type

| type | documents | maintainability | commands | process | format | other |
|---|---|---|---|---|---|---|
| agent | 258 | 847 | 924 | 1053 | 139 | 1717 |
| ai_policy | 4 | 0 | 0 | 29 | 0 | 8 |
| contributing | 270 | 249 | 1131 | 2389 | 133 | 741 |
| style_guide | 6 | 71 | 6 | 30 | 17 | 21 |

Counts outside maintainability are the labeller's tallies without quotes.

## Maintainability rules

- 1167 quoted rules; 215 checkable by a program; 64 repositories have at least one checkable rule.
- By criterion: types 163, cohesion 161, other 158, comments 145, dead_code_duplication 131, simplicity 109, error_handling 93, naming 91, readability_size 69, testability 41, file_length 6.
- Placement in the 110 group A repositories with both kinds labelled: agent file only 43, policy document only 9, both 31, neither 27.

## Amendment 1: rules confirmed by Aside

Written after the preregistered verdict above came out as none (R2-AMENDMENT-1.md). Aside put every quoted rule in one of the five categories without seeing the labeller's answer; a rule counts only when both call it maintainability.

- Confirmed: 1057 of 1167 quoted rules (90.6%). Aside's categories: maintainability 1057, other 64, process 28, format 13, commands 5.
- The 40 rules of the first check, asked twice: same category 39, same side of maintainability 39; maintainability in the second pass 33.

| repositories with at least one confirmed rule in | repositories | share | Wilson 95% |
|---|---|---|---|
| agent instruction files (group A, primary) | 95 / 149 | 63.8% | 55.8% to 71.0% |
| contributing guide (both groups) | 64 / 259 | 24.7% | 19.9% to 30.3% |
| style guide (both groups) | 5 / 6 | 83.3% | 43.6% to 97.0% |

**Amended verdict (post hoc):** agent instruction files carry maintainability rules (bar unchanged: 50% or more, lower bound 40% or more).

- Confirmed by criterion (confirmed / quoted): types 159 / 163, cohesion 154 / 161, other 129 / 158, comments 130 / 145, dead_code_duplication 112 / 131, simplicity 91 / 109, error_handling 86 / 93, naming 90 / 91, readability_size 66 / 69, testability 34 / 41, file_length 6 / 6.
- Confirmed rules checkable by a program: 200, in 59 repositories.
- Placement in the 110 group A repositories with both kinds labelled: agent file only 45, policy document only 8, both 27, neither 30.
