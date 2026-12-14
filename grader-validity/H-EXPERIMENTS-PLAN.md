# H15–H22: experiment designs and division of work (plan, not a preregistration)

Written 2026-12-14. This file replaces the first draft of the same day, which numbered the
measurement hypotheses H1–H7; the numbers below continue the project's hypothesis list (H1–H6,
H8–H13, H14) and match the plan document. Each experiment gets its own preregistration, committed
before its data is looked at; this file only fixes the plan.

Shared rules: preregister first; one experiment runs in one place only; local engines only
(`wrangler dev`, noCache, production never called); mergegrade-app code changes only on an
experiment branch, never merged without the user; V3 labels never leave `data-v3/`; one heavy
process at a time on the Mac; no external repository source is committed here.

## Hypotheses

Interventions (does the code get better?):

- **H15.** Improvement instructions work best on mid-score files (about 50–70).
- **H16.** The product's fix prompt (file, criterion, line) produces more structural change than a
  generic "improve maintainability" instruction.
- **H17.** Telling the agent which similar functions already exist (name and signature) reduces new
  duplication.
- **H18.** Small separate cleanup PRs (the 1–3 lowest files) work better than pressure inside a
  feature PR.
- **H11, H12** (round 2, still untested): enforce by checks instead of sentences; clean up during
  the work.

Signals (where to fix?):

- **H19.** Change history (hotspots) predicts reviewer flags beyond the score.
- **H20.** Cognitive complexity adds information beyond the score.
- **H21.** A yes/no checklist for analysability and cohesion makes changes visible (low expectation).
- **H22.** Analyzer line findings sit where reviewers comment.

Deferred: LLM cross-entropy as a signal, pairwise comparison by a stronger judge, rewording of
comments and error_handling (DT showed rewording did not help).

## Work packages

| package | hypotheses | where | files | cost |
|---|---|---|---|---|
| W1 change history | H19 | cloud (main experiment thread) | `h19-`, `H19-PREREGISTRATION.md` | none |
| W2 static measures | H20, H22 | cloud (second thread); Java and V3 data on the Mac | `h20-`, `h22-` | none |
| W3 new-duplicate prevalence | H17, stage 1 | cloud (third thread); Aside reading on the Mac | `h17-` | none |
| W4 intervention runs | H15, H16 | design in the cloud, runs on the Mac | `h15-` | about 3 h, US$2 |
| W5 checklist | H21 | wording and branch in the cloud; mining, labels, scoring on the Mac | `h21-` | about US$4, Aside 1.5 h |
| W6 reuse hint and in-work checks | H17 stage 2, H11, H12 | Mac, MergeReady harness | `h17-`, `t3-` | 6–7 h, needs approval |
| W7 separate cleanup PRs | H18 | our four repositories, two weeks | `h18-` | none |

## Verdict rules in one line each (the preregistrations are authoritative)

- **W1 / H19:** V4's 154 PRs and 745 files; history = commits touching the path in the 180 days
  before the PR's base commit. Pass if the history term has LR p < .01 with a positive sign in the
  within-PR conditional logit, and the leave-one-PR-out combination with history beats the same
  combination without it on within-PR concordance (95% CI lower bound > 0).
- **W2 / H20:** per-function cognitive complexity from the analyzer's tools; pass if the complexity
  term has p < .01 in the expected direction in both V3 (ordinal logit) and V4 (conditional logit)
  after score and size.
- **W2 / H22:** share of reviewer maintainability comment lines with an analyzer finding within
  ±3 lines exceeds the 97.5th percentile of 1,000 random placements.
- **W3 / H17 stage 1:** in 1,050 sampled PRs, added blocks that already exist in another file at the
  base and are not removed (move-detect token rules); prevalence × audited precision ≥ 5% keeps the
  reuse-hint arm in W6.
- **W4 / H16:** structural-change share at least 10 points higher with the product prompt (CI lower
  bound > 0) and validity no more than 5 points lower. **H15:** "valid and total +1.7 or more" is at
  least 15 points more frequent in the middle band than in both others.
- **W5 / H21:** checklist rose difference minus current rose difference, 97.5% CI lower bound > 0 on
  at least 130 newly mined pairs, with DT's guards.
- **W6:** merge-ready share +10 points with solved share no more than 5 points lower, 5 runs × 6
  public tasks per arm against the 2026-12-11 pilot baseline. The hint arm is dropped if W3 < 5%.
- **W7 / H18:** descriptive: checks pass on at least 90% of cleanup PRs and half are 200 lines or fewer.

## Order

1. Now, in parallel, no cost: W1, W2, W3.
2. After stage 1, on the Mac one at a time: W2's Java part, W4, W5. Needs the user's approval (about US$6).
3. After W3's result and approval: W6. W7 runs weekly for two weeks alongside.

Results are recomputed and gathered on `claude/project-thread-slp3yq` by the main experiment thread.
