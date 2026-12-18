# Reuse instruction that accepts small wrappers: does X use rise? (preregistration, 2026-12-18)

Asked by the project owner on 2026-12-18 15:05 KST ("앞서 말한 시험대로 지시문을 그렇게 바꿨을 때 X 사용량의 변화를
보고 확인해보자"). Follows LINEHINT-COMMIT-RESULTS.md (3e80d39, 05fb03f): from the commented commit, V used X in 7 of
22 and L in 5; of the 8 L runs with X in the list that did not use it, 7 examined X and declined it for a behaviour
difference. The question: is that caution the agent's or our instruction's ("if none fits, leave it; make no other
changes")?

## Tasks and harness

The same 22 tasks (commit-tasks.csv, status=task), the same commented-commit start, task text, line_hint list
(frozen e3fdc77), model, tools, permissions, footer and limits as LINEHINT-COMMIT-PREREGISTRATION.md (harness
dedup_run_c.py, f97a423). One run per task and condition, fresh session, order of W and W0 per task random with seed
20261219. Disk rule and guard unchanged.

## Conditions

V's opening ("This working copy implements the following task. ... Task: <task text>") is kept. Its review paragraph
is replaced by:

"Review that change. For each piece of logic it adds, check whether an existing function in this repository already
does the same or nearly the same thing. If one does, call it instead and remove the copy, even if that needs a small
wrapper, a small adjustment at the call site, or a small backward-compatible change to the existing function. Accept
small behaviour differences that the task does not depend on, and list each difference you accepted in your final
answer. If no existing function does nearly the same thing, leave the code as it is. Make no other changes."

- **W:** that text, then the line_hint list exactly as in L, then FOOTER.
- **W0:** that text, then FOOTER (no list).

Controls are the runs already made (runs-commit.jsonl, ccb8fe6): L for W (only the instruction differs), V for W0.
They were run earlier the same day with the same model and harness; this is recorded as a limit.

## Outcome and rule

- Outcome: `uses_x` as before (X called on an added line relative to base in the final working copy).
- **Primary, W against L:** "W better" if W's rate minus L's is at least 20 points, the one-sided sign test on
  discordant tasks gives p <= 0.05, and the difference stays above 0 with any one repository left out. "W better at
  a cost" if, in addition, W's median cost or median added lines exceed 1.3 x L's. No verdict with fewer than 15
  completed pairs or fewer than 6 discordant tasks (L's rate is 23%, below the 70% ceiling). Otherwise not shown.
- **Secondary, W0 against V:** the same rule, reported as a second verdict.
- Reading (the coordinator reads every W and W0 change against the commented commit, from diffs the Mac keeps whole,
  outside git), reported per run, not deciding: (a) X used at the place the maintainer flagged or elsewhere;
  (b) the existing function X itself changed; (c) a replacement by a function that does a different job (wrong swap);
  (d) a behaviour change the agent listed, and one it did not list but the diff shows; (e) changes outside the copy.
  If W's wrong swaps plus unlisted behaviour changes exceed L's by 3 or more tasks, the result is reported as "more X
  but riskier" whatever the verdict.

## Budget and records

44 runs, expected $3 to $5; stop at $15 list price. Results to dedup/runs-wrap.jsonl without diff, hint or answer text.
Full diffs against the commented commit, final answers and session ids stay on the Mac, outside git.
