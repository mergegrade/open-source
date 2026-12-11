# Exploratory notes, 2026-12-11 (not preregistered)

Two read-only looks at the V6 GoodCodeBench scores, made on request after V6b. Neither was
preregistered, so neither supports a public claim until rerun under a preregistration. No new
scoring. Code: `explore_models.py`, `explore_judges_vs_mergegrade.py`.

## 1. MergeGrade score by agent model

"vs task mean" = the run's after score minus the mean after score of all models on the same task,
averaged per model (models solved slightly different task sets). Before files average 65.1.
No confidence intervals, and score jitter is not yet measured (JITTER-PREREGISTRATION.md): with
the top ten models within 1.5 points, their order is not established.

| model | vs task mean | after mean | rise | share raised | resolved |
|---|---|---|---|---|---|
| gpt-6.1-terra | +1.03 | 68.2 | +3.30 | 78% | 72% |
| glm-5.3 | +0.91 | 67.7 | +2.82 | 85% | 42% |
| grok-4.7 | +0.89 | 68.6 | +2.92 | 80% | 52% |
| gpt-6.1-sol | +0.31 | 67.5 | +2.44 | 76% | 71% |
| gemini-4-carbon | +0.24 | 67.5 | +2.49 | 65% | 48% |
| claude-fable-5.2 | +0.22 | 67.4 | +2.40 | 81% | 73% |
| gpt-6-astra | -0.00 | 67.2 | +2.17 | 73% | 72% |
| deepseek-v4.1-flash-1017 | -0.08 | 67.3 | +2.17 | 63% | 29% |
| kimi-k3 | -0.19 | 67.2 | +1.85 | 70% | 41% |
| qwen3.8-27b | -0.42 | 67.5 | +1.98 | 67% | 32% |
| kimi-k3.1-pro | -0.49 | 66.8 | +1.70 | 68% | 42% |
| gpt-6-luna | -0.63 | 66.5 | +1.53 | 67% | 42% |
| gemini-3.8-flash | -0.79 | 66.5 | +1.29 | 57% | 27% |
| gemma-4-31b-it | -1.50 | 65.1 | +0.93 | 53% | 7% |

GLM-5.3 and Grok-4.7 score near the top but are resolved only 42–52% of the time, consistent with
"clean-looking edits that break behaviour" (V6b subset 2b).

## 2. The judges as graders, next to MergeGrade

Within-task pair concordance as in V6 (ties in the grader's value count ½; bootstrap over tasks,
2,000, seed 20261215). A judge's 1–5 `quality_score_1_to_5` is the grader; the reference is another
judge's `passed`, or "the other two judges both passed" (the grader's own verdict left out).

| reference | all runs: judge quality vs MergeGrade | subset 2b: judge quality vs MergeGrade |
|---|---|---|
| other two passed (Fable left out) | 0.747 vs 0.613 | 0.730 vs 0.673 (40 tasks, 590 pairs) |
| other two passed (Carbon left out) | 0.767 vs 0.605 | 0.811 vs 0.656 (50 tasks, 691 pairs) |
| other two passed (Astra left out) | 0.824 vs 0.613 | 0.740 vs 0.717 (36 tasks, 532 pairs) |
| resolved (3 of 3) | 0.78–0.94 vs 0.612 | 0.79–0.85 vs 0.679 (50 tasks, 726 pairs) |

Single-judge references, all runs: MergeGrade 0.59–0.63, other judges' quality 0.75–0.88, best
static 0.53–0.56. In 2b: MergeGrade 0.65–0.75, other judges 0.73–0.90, best static 0.54–0.67
(24–37 tasks).

Reading: the judges' lead over MergeGrade shrinks from 13–21 points to 2–16 points once rejections
for broken behaviour are set aside. Caveats: subset 2b is selected with all three judges' own
`behavior_preserved` / `no_regression` flags, so agreement among judges inside it is partly
circular (they already share that verdict) while MergeGrade never saw it; the judges also saw the
whole diff, the review comment, tests and the repository, MergeGrade one file. Small subsets
(MergeGrade CIs about ±0.09–0.12).
