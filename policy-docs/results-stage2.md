# Stage 2 results: R2 and R3 A (2026-12-14)

Preregistration: `PREREGISTRATION-R2-R3A.md` (1ac94bd). Generated reports: `results-r2.md`, `results-r3a.md`.
R3 A alone is summarised in `results-stage2-r3a.md`.

## Verdicts

| question | measure | result | bar | verdict |
|---|---|---|---|---|
| 2. Do the documents carry maintainability? | group A repositories with a maintainability rule in their agent instruction files | 97 / 149 = 65.1% (57.2% to 72.3%) | 50%, lower bound 40% | none: the labeller's precision check was 32 / 40 = 80%, below 85% |
| 3. Documents instead of tools? (sample A) | repositories whose documents carry a rule and that are below level 2 | 100 / 142 = 70.4% (62.5% to 77.3%) | 50% | none: rests on the same labels |

By the preregistration the labeller's result is not used when the precision check is under 85%. The
numbers are kept for reference and no verdict is drawn from them.

## R2 for reference

- 545 documents from 300 repositories; 538 labelled, 7 failed (all in one repository, Arize-ai/phoenix).
  38 quotes were dropped as not in the text; 2 texts were cut at 48,000 characters.
- Contributing guides carry maintainability rules much less often than agent files: 27.8% of
  repositories (72 / 259), against 65.1% for agent files.
- What the documents are mostly about, by the labeller's tallies: agent files other 1,717, process
  1,053, commands 924, maintainability 847, format 139; contributing guides process 2,389, commands
  1,131, other 741, maintainability 249, format 133.
- 1,167 quoted maintainability rules: types 163, cohesion 161, other 158, comments 145, dead code and
  duplication 131, simplicity 109, error handling 93, naming 91, function size and readability 69,
  testability 41, file length 6.
- 215 rules (18%) are checkable by a program; 64 repositories have at least one. That is the pool R4b
  would draw on (it needs 20 with a dated rule).
- In the 110 group A repositories with both kinds labelled, the maintainability rules sit in the agent
  file only in 43, in the policy document only in 9, in both in 31, in neither in 27.

## The two checks

- Precision: Aside put 32 of 40 quoted rules in maintainability (other 5, process 2, format 1). The 8 it
  placed elsewhere are mostly rules about one project's own code ("use the engine as it is", "do not
  expose internal upstream errors", "do not add heavy dependencies"), which sit between
  maintainability and "other".
- Recall: of 20 documents with no quoted rule, none held a clear maintainability rule. Deviation: the
  long documents were read through their lines that mention naming, functions, complexity,
  duplication, comments, types and the like, not line by line.

## Exploratory (not preregistered)

- Sensitivity of the primary share to the 80% precision: 85 of 149 repositories (57.0%) have two or
  more quoted rules in their agent files and 71 (47.7%) three or more; the median among those with any
  is 5. If each quote were right four times in five, independently, the expected share with at least
  one real rule is 63.0%.
- R3 A on the same labels: of the 142 repositories whose documents carry a rule, 121 (85.2%) show
  neither a maintainability gate nor AI review; 18 are at level 3.

## Notes

- List price reported by Claude Code for the labelling: US$14.35 (the estimate given before the run
  was about US$6 to 8; the decision card said about US$2). Wall time 7 minutes 23 seconds, 3 jobs.
- The failed repository was not re-run: under 5% of documents failed.
