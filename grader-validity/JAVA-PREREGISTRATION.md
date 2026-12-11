# J1–J2: is the Java wording at least as good as V3's? — preregistration

Registered 2026-12-11, before any score with the Java wording and before the app change that
adds it is deployed. Plan: Doc "MergeGrade Java 채점 지원 계획" (J1–J4). Product change:
mergegrade-app D-126 (branch `claude/project-thread-gw7gh8`, commit 367e23f).

## Why

V3 passed (same-size concordance 0.797) with a request that named the file "A Java file" but used
the TypeScript anchors for every criterion, because `.java` had no language in the app. D-126
gives Java its own anchors for `types`, `error_handling` and `testability` and its own
unchecked-cast rule (`@SuppressWarnings` naming unchecked, rawtypes or all). Before MergeGrade
grades Java with that wording, J1 asks whether it agrees with the experts at least as well as
the V3 request did, on the same files and the same analysis. J2 asks whether it is as stable.

The exact Java anchors are the `java` entries in mergegrade-app `src/scoring/rubric.ts` at
367e23f. They are not changed during J1 or J2.

## J0. Drift check (before D-126 is deployed)

The V3 scores are from 2026-12-09. To use them as the baseline, the first 20 files of
`v3-files.csv` (by file id) are scored again with the V3 request (`languageName: "Java"`,
`noCache: true`) while production still runs main 307f6e0 (`node j1-score.mjs <dataset-dir>
--drift` → `j1-drift.jsonl`).
- If all 20 totals equal their `v3-scores.jsonl` totals, `v3-scores.jsonl` is the baseline.
- Otherwise all 304 files are scored again with the V3 request before D-126 is deployed
  (`--baseline` → `j1-baseline.jsonl`), and that is the baseline. Either way it is reported.

## J1. Same experts, Java wording

**Data.** The V3 data unchanged: 304 classes (Schnappinger et al. 2020), labels and sources in
`data-v3/` (not committed), `v3-files.csv`, expert label as in V3 Amendment 1.

**Scoring.** After D-126 is deployed, every file once through `POST /internal/score-file`,
`noCache: true`, path ending `.java` and no `languageName` (the path gives Java, and the
instruction text is the same as V3's), one request at a time (`node j1-score.mjs <dataset-dir>`
→ `j1-scores.jsonl`). The engine has no analyzer counts here, as in V3: the PMD cross-check is
J4, not J1. Unscored files are dropped and counted; a file is compared only if both the
baseline and J1 scored it.

**Analysis (`j1_analyze.py`, functions of `v3_analyze.py`).**
- **Primary 1:** ordinal logistic, expert ~ log(lines) + J1 score; LR p for the score.
- **Primary 2:** same-size concordance of the J1 score (V3's definition), 95% CI by bootstrap.
- **Primary 3 (non-inferiority):** paired bootstrap over files (1,000, seed 20261211):
  concordance(J1) − concordance(baseline), each resample computing both on the same files.
- **Verdict:** **pass** if Primary 1 has a positive coefficient with p < .01, Primary 2 is
  ≥ 0.65, and the 95% CI of Primary 3 has its lower bound above −0.05. Otherwise **not shown**.
- **What follows:** pass → Java is added to `GRADED_LANGUAGES` with the Java wording.
  Not shown → Java is graded with the V3 configuration (shared wording, the `java` anchors
  removed, the Java cast rule kept only if J4 finds no false matches), and the Java wording
  stays a research question.
- **Secondary, no verdict:** the difference's point estimate and whether its CI lies above 0
  (reported, not claimed as better); the same with the mean of the 8 LLM criteria; for each of
  `types`, `error_handling`, `testability` the mean change and Spearman with the experts, J1 vs
  baseline; per-project Spearman (V3 was weak on junit4 0.46, jsweet 0.53, diary 0.30); the
  number of files with a Java cast match and their `unchecked_casts` score.

## J2. Stability with the Java wording

Same design and pass rules as V1 (`PREREGISTRATION.md`), on Java:
- **Sample:** 50 of the 304 files with 60–600 lines, stratified by line-count quartile, at most
  12 per project, seed 20261211.
- **Retest:** each scored 5 times. Pass: ICC(1,1) ≥ 0.90 and median per-file range ≤ 2.
- **Invariance:** I1 google-java-format (pinned version named in the amendment that adds the
  script), I2 the longest run of adjacent methods reversed, I3 the import block sorted.
  Pass: ≥ 95% of applicable variants within 2 points of the mean of the 5 originals.
- **Sensitivity:** D1 names, D2 magic numbers, D3 comments, D4 swallowed errors (`catch` bodies
  emptied), D5 duplication, D6 types (type arguments removed to raw types, parameters widened
  to `Object` with casts at uses). Each rule with ≥ 15 applicable files passes if ≥ 80% of
  variants drop and the mean drop's 95% t CI is below 0.
- **Verdict:** stable if retest, invariance and ≥ 5 of the 6 rules (excluding insufficient
  ones) pass.

The J2 sample, transforms and their tests are committed in an amendment before any J2 score.
J2 runs after J1 on the same deployment.

## Order and approvals

1. This file, `j1-score.mjs`, `j1-join.mjs` and `j1_analyze.py` committed (no score yet).
2. J0 on the Mac mini (user "승인" needed), before D-126 is merged and deployed.
3. D-126 merged and deployed by the user.
4. J1 scoring, join, analysis; J2 amendment, then J2.

Every result is reported whatever the verdict. The rubric is not changed during scoring.
