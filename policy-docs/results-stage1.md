# Stage 1 results: R1 and R4a (2026-12-14)

Preregistration: `PREREGISTRATION-R1-R4A.md` (commit c24f724, before any data).
Generated reports: `results-r1.md`, `results-r4a.md`. This file adds the reading and the notes.

## Verdicts

| question | measure | result | bar | verdict |
|---|---|---|---|---|
| 1. Do the documents exist? | repositories with a root agent instruction file | 251 / 600 = 41.8% (38.0% to 45.8%) | 25%, lower bound 20% | common |
| | repositories with a root policy document | 386 / 600 = 64.3% (60.4% to 68.1%) | lower bound 50% | common |
| 4a. Are they cited in review? | maintainability comments that cite a document (rule) | 3 / 552 = 0.5% (0.0% to 1.8%) | 10% | rarely cited |
| | the same, hand-checked | 1 / 552 = 0.2% | | |

Gate to stage 2: passed (251 repositories with a root agent file; 60 needed).

## Reading

- Agent instruction files are in two of five popular, active repositories: AGENTS.md 34.3%,
  CLAUDE.md 22.0%, Copilot instructions 5.2%, Cursor rules 3.7%. More in TypeScript (57.8%)
  than Python (34.5%) or JavaScript (26.5%), and more in larger repositories
  (35.9% at 2,000 to 4,999 stars, 53.7% at 20,000 and more).
- They are new: of the 251 repositories, 188 added their first root agent file in 2026,
  57 in 2025, 6 before 2025.
- Contributing guides are in 58.8%; a separate style guide (1.3%) or AI policy file (1.0%)
  is rare. A third of contributing guides (117 of 353) name AI tools in their text.
- 33.0% have both kinds, 31.3% a policy document only, 8.8% an agent file only, 26.8% neither.
- In review the documents are almost never named. Of 552 maintainability remarks, the
  rules matched 3 and one of them really cites a project document (an AGENTS.md naming
  rule, apache/airflow). Among the other 1,784 comments 3 matched and 2 are real (the
  contribution guide on changesets, withastro/astro). None of 100 unmatched maintainability
  remarks read by hand cites a document.
- Reviewers appeal to unwritten convention a little more often ("we usually", "the
  convention is"): 16 of 552 (2.9%) maintainability remarks.
- This is not because the documents were missing: 21 of the 28 repositories have a root
  agent file and 23 a contributing guide.

## Exploratory (not preregistered)

- 420 of the 552 maintainability remarks were written after their repository had added
  an agent instruction file (dates in `r4a-dates.csv`). All 3 rule matches are among them,
  so timing does not explain the low share.

## Notes and deviations

- The preregistration says 2,335 labelled comments; the label file holds 2,336 (552 M,
  1,784 O). The count was taken with `wc -l` on a file without a final newline.
- 672 repositories were processed to reach 642 valid ones; 30 were stale (head commit
  before 2026-09-15), none failed to clone. The first 600 valid ones are the sample.
- R4a counts naming a document. A reviewer who applies a documented rule without naming
  it is not counted, so this is a lower bound on use; R4b (violations before and after a
  rule is added) is the test of whether rules are followed.
- R1 says the files exist, not what they say. Whether they carry maintainability rules is R2.
- Document texts fetched for sizes are kept outside the repository.
