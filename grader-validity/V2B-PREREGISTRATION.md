# V2b: does the score rise when developers really refactor? — preregistration

Registered 2026-12-09, before any V2b label was collected. Plan: Doc "유지보수성 채점기 성능 입증:
추가 실험 계획" (V2 result section).

## Why V2b, and what was already seen

V2 (V2-PREREGISTRATION.md) matched 143 "refactor" file changes, chosen by commit subject, to
feature/fix controls. Its label audit failed: an independent reviewer judged only 15 of 40
(37.5%) to be behaviour-preserving clean-ups, below the 85% threshold, and the preregistered
fallback (conventional `refactor:` subjects) was inconclusive (results-v2*.md, commit 6351a31).

**Already seen before this registration:** V2's scores and results for all 143 pairs (about 103
of the 199 candidates below were in them), the 40 audit labels, and an exploratory split in which
14 of the 15 audited-Y items rose. V2b therefore (a) labels first, before any pair is formed,
(b) leaves the 40 audited items out of the primary analysis, and (c) rescores every file change
afresh rather than reusing V2's scores.

## Labels

- **Items:** all 239 refactor candidates of `v2-candidates.csv` (V2's mining rules, unchanged),
  in a seeded order (`v2b-label.mjs`, seed 20261210), 6 batches of 40 (last 39). The 40 items
  V2 audited are mixed in without marking.
- **Labeller:** Aside, run by the user, with exactly the V2 audit question and rules (prompt
  files `v2b-label-batch{1..6}-prompt.md`; diff of the one file, `-U2`, cut at 160 lines). It
  sees no score. Its tables are saved as `v2b-labels.csv` (item,label) without edits.
- **Labeller check:** agreement with the V2 audit on the 40 re-labelled items must be ≥ 85%.
  Below that, the labels are not trusted and V2b stops with no verdict.
- **Minimum size:** the primary needs ≥ 40 matched pairs; fewer and V2b stops with no verdict.

## Sample

Refactor candidates labelled Y and not audited in V2 are drawn and matched to controls with V2's
`pairs()` unchanged (≤ 15 per repository, ≤ 200, seed 20261209; nearest control of the same
repository, without replacement) → `v2b-pairs.csv`. Sensitivity: the same with the audited Y
items included → `v2b-pairs-all.csv`. Both files are committed before scoring.

## Scoring

Both sides of every file change in both files are scored again with the production engine
(`v2-score.mjs`, `POST /internal/score-file`, `noCache: true`, one request at a time) into
`v2b-scores.jsonl`, which records the time of each request. The engine's rubric is not changed
between the first and last request.

## Analysis

V2's analysis unchanged (`v2-analyze.mjs` pointed at the V2b files): share with Δ > 0 among
refactors and controls, difference with 95% CI by bootstrap over refactor commits (2,000, seed
20261209).

- **Verdict (primary only):** **pass** if the refactor share ≥ 65%, the difference ≥ 15 points
  and the CI's lower bound > 0; **no effect** if the CI lies within ±5 points; otherwise
  **inconclusive**.
- Secondary, no verdict: mean Δ, commit-clustered OLS, language split, criteria; the sensitivity
  file; the Y share among candidates.

Every result is reported whatever the verdict.

## Amendments

(none yet)
