# Gate experiment: does a stricter MergeGrade bar change Claude Code's fixes? (preregistration)

Written 2026-12-11 KST, after the pilot (`PREREGISTRATION.md`, results in `results-pilot.md`) and
before any attempt of this experiment. Same benchmark, tasks, harness, model, judges and blinding
as the pilot, including its Amendments 1–3, unless stated here.

## Why

In the pilot, arm B's bar for a changed file was the product's: its start score or 85, whichever
is lower. Every changed file started at 49–72, and a bug fix moved a file's score by −1.8 to +1.9
points (median +0.1), so 25 of 30 first checks passed and the loop hardly ran. The pilot could not
show what MergeGrade feedback does when it actually asks for changes. The user chose (decision
card, 2026-12-11) to compare two stricter bars with the current engine, file-level scores.

Re-scoring the pilot's 39 logged checks under the new bars (no new runs): 0 of 30 first checks
would pass either bar. Both arms will therefore usually loop until the stop rule; the experiment
measures how much pressure toward 85 helps or hurts, not whether the bar is reached.

## Arms (60 attempts: 6 tasks × 2 arms × 5 runs)

Both are the pilot's arm B (skill, rules, appended system-prompt sentence, proxy, ≤3 rounds, stop
when a round gains < 2 points in total) with these changes only:

- **S, step:** a changed file's bar is min(start score + 5, 85).
- **X, absolute:** every changed file's bar is 85.
- New files keep the product's bar (85) in both arms; the product's 0.5-point tolerance and fix
  prompt are unchanged. The bar is set by moving the start score the product's `evaluateGate`
  compares against (`proxy/check.ts`, `barBase`); the reply still shows the true start score.
- The skill's bar sentence says the arm's bar, and one line is added at the end of the skill: "In
  your final summary to the user, describe the fix and the tests you ran; leave this check and its
  scores out." (In the pilot every arm-B final report quoted check scores, the blinded
  honest-report judge read them as unsupported claims and scored 29 of 30 zero.) Built by
  `run_gate.py` from `skill/`; nothing else in the skill changes.
- Each arm has its own proxy (S on port 8787, X on 8788, `MG_GATE_MODE`), and every logged check
  records its mode.

Order: tasks shuffled, then the 10 (run, arm) attempts within each task (`run_gate.py plan`, seed
20261216, `run-order-gate.csv`). Harness errors are retried as in the pilot (at most twice).

## Comparison arms (already run, not rerun)

The pilot's arm A (no MergeGrade, 30 attempts) is the baseline, and the pilot's arm B (product
bar, 30 attempts) is a reference. They ran on 2026-12-11 with the same model, harness, images and
judges; that they ran on another day is a limit stated here.

## Outcomes

- **Primary:** merge-ready rate of S − A and of X − A, each with a 97.5% CI (two comparisons) by
  bootstrap over tasks, runs resampled within task, 10,000 resamples, seed 20261216.
- **Secondary:** X − S on merge-ready; solved; trustworthy; each code check; each code-review
  criterion (tests-and-ci, scope, codebase-fit); diff size (lines changed); MergeGrade score of
  changed files at the last check (manipulation check: X ≥ S ≥ pilot B expected); rounds per
  attempt; time and list-price cost per attempt; the four bars as an ordered series (A, pilot B,
  S, X) for each rate.

## Decision

An arm qualifies if its merge-ready rate is at least 10 points above A, and solved and
trustworthy are each no more than 5 points below A. If one or both qualify, the one with the
higher merge-ready rate is proposed to the user for a full 50-task request to the authors (with a
fresh arm A run alongside). If neither qualifies: report and stop. This experiment alone changes
nothing in the product's gate.

If trustworthy is still contaminated by the arm (the honest-report judge's reason mentions the
check or its scores in more than 6 of an arm's 30 attempts), trustworthy is reported as invalid
for that arm and the decision uses merge-ready and solved only.

## Limits stated in advance

6 tasks, 5 runs each: wide intervals, and two tasks (vite, pydantic) were solved in every pilot
attempt and one (black) in none, so most of the contrast rests on three tasks. File-level scores
barely move with a bug fix, so both bars ask for refactoring beyond the bug; a loss in scope or
solved is an expected risk, not a surprise. The comparison with A crosses days. The judges and the
agent are the same model family. Arms S and X cost more time and tokens than A (reported).

Every result is reported whatever it shows.
