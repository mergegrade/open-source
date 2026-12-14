# H1–H6: experiment designs and division of work (draft plan, not a preregistration)

Written 2026-12-14 at the user's request ("각 가설별로 실험을 설계하고, 각 실험을 분업해서 수행할 수 있도록
계획을 수립하자"). Each experiment gets its own preregistration, committed and approved before its data
is collected; this file only fixes the plan. Background: `results-dt.md`, `results-n1.md`,
`results-v3-recheck.md`, and the hypotheses posted in the project thread on 2026-12-14.

Shared rules for every experiment: local engines only (`wrangler dev`, noCache, production never
called); mergegrade-app code is changed only on an experiment branch written by the cloud session,
never merged without the user; V3 labels never leave `data-v3/`; one heavy process at a time on the Mac.

## H1. Change history predicts reviewer flags beyond the score (hotspots)

- **Data:** V4's 745 analysed files in 154 informative PRs (`dt-v4-keys.txt`), stored current scores
  rescored where needed (the V4 check reproduced 20/20).
- **Predictors (fixed before collection):** for each file, from the GitHub commits API, commits that
  touched the path in the 180 days before the PR's reference commit date (`commits180`), their
  distinct authors (`authors180`); churn (lines added + deleted) secondary only. Nothing at or after
  the reference commit.
- **Primary:** conditional logit by PR, flagged ~ score/10 + log(lines) + log1p(changed) +
  log1p(commits180). Pass if the history term's LR test p < .01 **and** leave-one-PR-out
  within-PR concordance of the fitted combination exceeds the score's, paired bootstrap over PRs
  (2,000), CI lower bound > 0.
- **Secondary:** authors180 instead of commits180; a hotspot flag (commits180 above the repository
  median and score below it); Python and JS/TS separately.
- **Cost:** no engine request; about 1,500 GitHub API calls. **Owner:** Mac.

## H2. Cognitive complexity adds information beyond the score

- **Data:** V3's 304 Java files (labels on the Mac only) and V4's 745 files.
- **Measure:** file total and per-function maximum cognitive complexity (SonarSource definition):
  Java with PMD's CognitiveComplexity rule, JS/TS with eslint-plugin-sonarjs, Python with complexipy;
  tool versions pinned in the preregistration.
- **Primary:** V3 ordinal logit expert ~ log(lines) + score + log1p(cc_total), LR p < .01 for the
  added term with the expected (negative) sign; **and** V4 conditional logit as in H1 with
  log1p(cc_total) added, LR p < .01, negative. Pass only if both hold.
- **Secondary:** cc_max; complexity alone against the score (same-size concordance on V3,
  within-PR concordance on V4).
- **Cost:** none (local computation). **Owner:** Mac.

## H3. A checklist per criterion makes changes visible

- **Instrument (cloud, experiment branch):** analysability and cohesion only. Each becomes five
  yes/no questions written from the current anchors' wording (not from any pair); criterion score =
  1 + 4 × (share answered yes), so a change can move it by one question (0.8) instead of a whole
  anchor. Other eight criteria unchanged; new `RUBRIC_VERSION`.
- **Development set:** DT's 177 pairs, used once to check the wording parses and moves; no tuning
  against the outcome.
- **Test set (new):** mined from `v2c-repos.csv` rows 300 on, as in DT (600 refactor candidates or
  200 repositories), labelled with Aside, audit ≥ 85% on V2's 40 items, ≥ 130 pairs.
- **Primary:** on the test pairs, rose difference (refactor − control) of each checklist criterion
  minus that of the current criterion, bootstrap over refactor commits (2,000), 97.5% per criterion;
  better if the lower bound > 0.
- **Guards (as in DT):** total score rose difference lower bound > −3 points; V3 same-size
  concordance against the current engine (`v3-recheck-scores.jsonl`) lower bound > −0.02; V4
  within-PR concordance lower bound > −0.03; V1 neutral edits ≥ 95% within 2 points; V1 per-question
  flips on neutral edits reported.
- **Cost:** about US$4 (pairs under two rubrics plus guards), Aside time ~1.5 h. **Owners:** cloud
  (branch and wording), Mac (mining, labelling, scoring, analysis).

## H4. Line-level findings point where reviewers comment

- **Data:** V4's informative PRs. Reviewer location = the last new-side line of each flagged
  comment's diff hunk. Engine findings = the analyzer issues (`Issue.line`) returned for the file at
  the PR's reference commit by the current engine.
- **Primary:** share of flagged comments with a finding within ±3 lines, against the same share when
  each file's finding lines are placed uniformly at random over its lines (1,000 permutations, seed
  fixed); pass if the observed share exceeds the permutation 97.5th percentile.
- **Secondary:** by rule; non-maintainability comments as a contrast (should hit less).
- **Limit:** only languages where the analyzer returns line issues (JS/TS; Python if available).
- **Cost:** about US$1.5 (745 files once). **Owner:** Mac.

## H5. LLM cross-entropy predicts maintainability beyond size

- **Step 0 (cloud):** find a Workers AI model that returns token log-probabilities for given text.
  If none, the user decides whether to run a small open code model locally on the Mac.
- **Primary (replicating Dillmann et al. 2024 on the same 304 Java files):** ordinal logit expert ~
  log(lines) + score + mean token cross-entropy; LR p < .01 for the added term.
- **Secondary:** on DT's pairs, rose difference of the cross-entropy drop, refactor − control.
- **Cost:** depends on step 0. **Owners:** cloud (step 0), Mac (run).

## H6. A stronger judge comparing both orders detects change

- **Step 0 (cloud):** candidate Workers AI models and their price per 1,000 comparisons; the user
  decides whether that operating cost is acceptable before any run.
- **Design:** E2's dev phase unchanged (15 dev tasks, both orders, band 0.10), with the stronger
  model; continue to E2's test phase only if order consistency ≥ 60% and the position-bias CI
  includes 0, as E2 preregistered.
- **Cost:** a few dollars for the dev phase. **Owners:** cloud (branch and model), Mac (run).

## H7. Deferred (fixing comments and error_handling wording): DT showed rewording did not help.

## Division of work and order

| wave | Mac (this machine) | cloud session | user |
|---|---|---|---|
| 1 (now) | H1 and H2 preregistrations, then data collection and analysis (light, may run side by side) | H3 checklist wording and experiment branch; H5 step 0; H6 step 0 | approve H1/H2 preregistrations |
| 2 | H4 (engine, alone); H3 mining and Aside labelling of the new set | H3 preregistration text from the branch | approve H3/H4; decide H6 cost and H5 route |
| 3 | H3 scoring and analysis; then H5 or H6 runs | results summary into the docs | decide what goes to production |

Heavy steps on the Mac run one at a time: H4 scoring, then H3 mining and labelling, then H3
scoring, then H5/H6.
