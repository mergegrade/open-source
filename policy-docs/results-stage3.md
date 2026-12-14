# Stage 3 results: R3 B and R4b (2026-12-14)

Preregistration: `PREREGISTRATION-R3B-R4B.md` (9e5a165). Generated reports: `results-r3b.md`, `results-r4b.md`.

## Verdicts

| question | measure | result | bar | verdict |
|---|---|---|---|---|
| 3. Documents instead of tools? (sample B) | concluded threads that chose a document or an agent file; that chose automation | 10 / 26 = 38.5% (22.4% to 57.5%); 2 / 26 = 7.7% (2.1% to 24.1%) | 60% or more; 20% or fewer; 30 concluded threads | none: 26 concluded threads |
| 4. Are written rules followed? (R4b) | treated rate after / before, beyond control | 0.77 (0.43 to 1.38), 12 repositories | 0.70 or lower, upper end below 1; 20 repositories | none: 12 repositories |

Neither experiment reached the number of cases its verdict needs. The numbers are descriptive.

## R3 B: what projects chose

- Search (Mac mini, `gh`): 14 title phrases, issues and discussions since 2025-01-01. 1,063 candidates
  with a comment in repositories of 500 stars or more; screening kept 336; one per repository with a
  second participant left 289; 80 drawn (53 issues, 27 discussions). Both labellers labelled all 80.
- Concluded: Claude Code 29, Aside 41, both 26 (agreement on this label 62 / 80). 54 of 80 threads
  have no maintainer decision that both labellers see.
- Among the 26 concluded by both: a document 8, an agent file 2 (10 with either), a ban 2 (both also
  documents), case-by-case handling 6, automation 2 (either labeller), and 9 where the two do not
  agree on any means (declined to act, or one labeller's "manual" only).
- Automation is rare whichever way it is counted: 4 of 80 threads by either labeller, 0 of the 10
  that chose a document.
- Not preregistered, for scale: counting a label when either labeller gives it, 22 of 44 concluded
  threads chose a document or agent file (50%) and 3 chose automation. Among the 11 concluded threads
  with three or more comments, 4 chose a document.
- Eight sampled threads share the title pattern "Protect <project> from AI slop PRs" and, by the
  quotes the labellers copied, propose GitHub Actions to the project from outside; the copied
  maintainer answers decline or close them ("we prefer to keep this manual for now", "I don't trust
  these GitHub Actions"). The cloud thread did not read the threads; this rests on the quotes.

Reading: tools are seldom what a project decides on, which fits the claim. "They choose documents" is
not shown: where a decision is visible, a document is the most common single answer but under half,
and most threads end without a decision.

### Deviations and limits

- The first search stopped early because GitHub returned pages of 98 or 99 items before the end. The
  stop rule was fixed in collection code (26a294d) and the search re-run from scratch before
  screening; nothing had been labelled.
- Two issue queries hit GitHub's 1,000-result cap: "AI generated" / "AI-generated" (3,039 results,
  997 fetched) and "AI assisted" / "AI-assisted" (1,975, 994). Those phrases also match many product
  threads, which screening removes.
- Many sampled threads are short (33 have one comment, 20 have two).
- List price: screening US$3.02; Claude Code labelling not recorded per call, about US$3 to 5.

## R4b: after a rule is written, does new code follow it

- Of the 200 confirmed checkable rules, 73 map to a line pattern (36 repositories) and 4 are
  file-length rules; 73 of the 77 were dated since 2025. 33 repositories have an event day; 23 have
  both 90-day windows (9 rules are too recent, 1 too old).
- 12 repositories enter the comparison; 8 have under 5 treated matches in the two windows (6 of them
  none before and none after: the rule states what the code already did) and 3 have no code before
  the rule.
- Treated rate after / before 0.85 (0.45 to 1.55); control 1.11 (0.90 to 1.40); ratio of ratios 0.77
  (0.43 to 1.38). In 8 of the 12 the treated rate falls beyond the control, in 4 it rises.
- 14 of the 23 repositories still add lines that match their own rule's pattern after the rule
  (median 0.20 per 1,000 added lines).
- After the rule, pooled over the 23: human commits 3.43 matches per 1,000 added lines, agent commits
  3.11. One repository (Azure/azure-sdk-for-js) holds most of both totals.
- File length: one repository with windows (limit 700 lines): 13 of 152 new files over the limit
  before, 1 of 71 after.

### Deviations and limits

- The mention expression for `any` also matches the ordinary word, so the `any` pattern is never a
  control. Found after the run; left as preregistered.
- "No match before the rule either" in `results-r4b.md` (9) includes the 3 repositories with no code
  before the rule.
- A regular expression over added lines is rough (generated SDK code, tests and comments count), the
  same before and after.
