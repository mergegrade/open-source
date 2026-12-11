# X1d results: stopped at pair selection (2026-12-09)

Preregistered in `X1D-PREREGISTRATION.md` (d2e3ddb). Candidates mined before scoring
(`x1d-candidates.csv`, 550017f); scores in the preregistered order in `x1d-scores.csv` (7a3d631).

- Candidates: 307 real commits (sizes within ±30%), 132 of them X1c candidates whose X1c scores
  were reused; 175 newly scored with the production engine.
- **Pairs kept: 0.** 305 failed the 10-point gap (rule 6). The 2 that reached it failed the
  comment rule (rule 7): mui/material-ui `netlify/edge-functions/og-image.tsx` 44.3 → 57.5
  (comment lines 4 → 12) and n8n `stream-processor.ts` 62.2 → 73.6 (comment lines 45 → 83).
  12 of 307 changed by 5 points or more, 3 by 8 or more.
- By the stop rule (fewer than 8 pairs) **no trials were run and there is no verdict.**

Reading (not a test): with X1c, real same-file rewrites of similar size rarely move the
MergeGrade score; X1's ≥ 10-point gaps came from versions written by Claude Code. X1's lines-edited
figure (0.841) has no confirmation from real before/after pairs and is not used in public.

Limitation: X1c/X1d scores carry no rubric version. The production rubric was 2026-12-01 and
mergegrade-app main had no commits between the two scoring runs (2026-12-08 to 2026-12-09).
