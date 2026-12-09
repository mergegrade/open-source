# X1c results: stopped at pair selection (2026-12-09)

Preregistered in `X1C-PREREGISTRATION.md` (7988697, Amendment 1 920f255). Candidates mined before
any scoring (`x1c-candidates.csv`, d62d23c); scores in the preregistered order in
`x1c-scores.csv` (8fd8302).

- Candidates: 132 real commits in 16 of the 18 TypeScript/JavaScript repositories (rules 1-5).
- All 132 were scored with the production engine (the run did not reach 12 kept pairs, so it
  went through the whole list).
- **Pairs kept: 0.** No candidate's two versions differed by 10 points or more (rule 6).
  Largest absolute change 9.0 points (TanStack/query
  `angular-query-devtools.component.ts`, 72.1 → 81.1); median absolute change 1.1; 3 of 132 at
  5 points or more. 78 commits raised the score, 47 lowered it.
- By the preregistered stop rule (fewer than 8 pairs), **no trials were run and there is no
  verdict.** No pairs were made by other means.

Reading (not a test): when developers rewrite a file of the same size and keep its exports, the
MergeGrade score of that file moves little. The ≥ 10-point gaps in X1 came from versions written
by Claude Code. X1's secondary figure (lines edited 0.841) therefore still has no confirmation
from real before/after pairs.
