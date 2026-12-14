# H20: does cognitive complexity add information beyond the score? — preregistration

Registered 2026-12-14 (KST) before any source file was fetched or measured and before any
complexity value was computed. Plan: Doc "유지보수성을 높이는 방법: 3차 가설과 검증 계획", tab
"실험 설계와 분업", W2 (the same hypothesis is H2 in `H-EXPERIMENTS-PLAN.md`). Owner: cloud
thread W2 for V4; the Mac runs the V3 part (its data stays on the Mac). Cost: none (no engine
request, no model call).

## Hypothesis

A file's cognitive complexity (SonarSource definition) carries information about
maintainability that the MergeGrade total and file size do not: more complex files are flagged by
reviewers more often (V4) and rated less maintainable by experts (V3), with score and size held
fixed. If it holds, complexity is a candidate new measure in the rubric.

## Measure (fixed now)

- **Per-function cognitive complexity**, the same tools and versions the analyzer uses
  (mergegrade-analyzer `7b5ffd1`):
  - JS/TS: ESLint 9.39.5, `eslint-plugin-sonarjs` 4.2.3 rule `sonarjs/cognitive-complexity`
    with threshold **0** (so every function with complexity ≥ 1 is reported; its value is read
    from the message "from N to"), parser `typescript-eslint` 8.74.0 with the analyzer's options
    (`rubricConfig`). Functions not reported have complexity 0.
  - Python: `complexipy` 9.0.0 `file_complexity`, every function.
  - Java (V3, Mac): PMD 7.30.0 `category/java/design.xml/CognitiveComplexity` with
    `reportLevel` **1**; value from the message "complexity of N". Methods not reported are 0.
- **File values:** `cc_max` = the largest function value (0 if none); `cc_excess` = sum over
  functions of max(0, value − 15); `cc_total` = sum of all function values.
- A file that does not parse (ESLint fatal message; complexipy error; PMD processing error) or
  cannot be fetched is dropped and counted.

## V4 part (cloud, `h20-fetch.mjs`, `h20-measure.mjs`, `h20_measure_py.py`, `h20_analyze.py`)

- **Files:** exactly V4's analysis set: `v4_analyze.file_table` with
  `V4_LABELS=v4-labels-final.jsonl` (154 informative PRs, 745 files in `results-v4.md`).
- **Content:** each file as it was at its PR's reference commit (`v4-prs.csv` `ref`, the commit
  that was scored), fetched from `raw.githubusercontent.com` into a folder outside the
  repository. Sources are never committed; `h20-v4-cc.csv` records path keys, SHA-256 of the
  fetched bytes, and the measured values only.
- After drops, the informative-PR rule (≥ 1 flagged and ≥ 1 clean file) is applied again. V4's
  minimum of 100 informative PRs still applies; below it, no verdict.
- **Model:** conditional logistic regression with the PR as stratum (as V4):
  flagged ~ score/10 + log(lines) + log(1 + changed) + **log(1 + cc_max)**.
  Likelihood-ratio test of the added term against the same model without it (1 df).
- **V4 criterion:** LR p < .01 **and** a positive coefficient (more complex → more often
  flagged).

## V3 part (Mac, `h20-java.mjs`, `h20_v3.py`)

- **Files:** V3's 304 Java files in `data-v3/` (labels and sources stay on the Mac;
  `v3-files.csv` and `v3-labels.sha256` identify them). Score = V3's registered scores
  (`data-v3/v3-data.csv`, as `v3_analyze.py` reads them).
- **Model:** ordinal logistic (statsmodels `OrderedModel`, logit), expert ~ log(lines) + score +
  **log(1 + cc_max)**, LR test against expert ~ log(lines) + score (1 df).
- **V3 criterion:** LR p < .01 **and** a negative coefficient (more complex → lower expert
  rating; `expert` is higher = more maintainable).

## Verdict

**Pass** only if both the V4 and the V3 criterion hold. Otherwise **not shown**, with each
part's coefficient, CI and p reported. No other measure, model or subset can change the verdict.

## Secondary (reported, no verdict)

- `log(1 + cc_excess)` and `log(1 + cc_total)` in place of `cc_max`, same models.
- Complexity without the score: V4 within-PR concordance of `cc_max` (flagged file more complex
  than a clean file of the same PR, ties ½), against the score's 0.598; V3 same-size
  concordance of `−cc_max`, against the score's 0.797.
- V4 JS/TS and Python separately (≥ 20 informative PRs each, else "too few").
- V3 with the current-engine scores (`v3-recheck-scores.jsonl`) in place of the registered ones.
- Spearman correlation of `cc_max` with the score and with log(lines).

## Limits stated in advance

Complexity and size are strongly related; log(lines) is in every model, but a residual size
effect can still pass through `cc_max`. The score already contains a cognitive-complexity
penalty through its static checks, so a null result may mean "already counted", not "no
information". V5 found complexity metrics only directionally right. A pass says complexity adds
information for these two datasets; it does not say how much it should weigh in the rubric.

Every result is reported whatever the verdict. An unfavourable result stays in this repository
and is not published outside it.
