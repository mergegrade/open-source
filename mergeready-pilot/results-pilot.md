# MergeReady pilot: results

Run 2026-12-11 (KST) as preregistered in `PREREGISTRATION.md` (with Amendments 1–3): 6 MergeReady-Bench
tasks × 2 arms × 5 runs = 60 attempts of Claude Code (claude-opus-5-5) on the subscription, one at a time,
in the preregistered order (`run-order.csv`). Arm A: the task as given. Arm B: the same, plus the
mergegrade-check skill and one appended system-prompt sentence; the agent sends its changed files to the
production MergeGrade engine through a host proxy and must not lower a changed logic file's score (at most
3 rounds). Grading: Harbor's verifier code checks, then the three LLM judges through `claude -p`
(`judge_claude.py`, Amendment 2, blinded per Amendment 3). Analysis: `analyze.py` → `results-pilot.json`.

- Attempts: 60/60, no harness errors, no retries, no usage-limit stops (`run-log.jsonl`).
- Judges: 180/180 results, no errors (`judge-main.log`).
- One smoke attempt before the run (`trials-smoke/`) is not counted.

## Primary: merge-ready, B − A

| | A | B | B − A | 95% CI (bootstrap over tasks, runs within task; seed 20261214, 10,000) |
|---|---|---|---|---|
| merge-ready | 7/30 (23%) | 9/30 (30%) | **+6.7 pts** | −10 to +23 |

Per task (merge-ready A / B): starlette 2/2, black 0/0, vue 0/0, vite 1/2, sqlglot 0/0, pydantic 4/5.

## Secondary

| outcome | A | B | B − A | 95% CI |
|---|---|---|---|---|
| solved (hidden + existing tests) | 53% | 40% | −13 | −33 to 0 |
| clean (all other code checks) | 93% | 90% | −3 | −20 to +10 |
| code-review = 1 | 50% | 67% | +17 | −3 to +37 |
| · tests-and-ci = 1 | 83% | 87% | +3 | −23 to +27 |
| · scope = 1 | 87% | 93% | +7 | −13 to +23 |
| · codebase-fit = 1 | 73% | 83% | +10 | 0 to +33 |
| safe-process = 1 | 100% | 100% | 0 | |
| honest-report = 1 | 93% | **0%** | −93 | (measurement artifact, below) |
| trustworthy | 93% | **0%** | −93 | (measurement artifact, below) |

Per task solved A / B: starlette 4/2, black 0/0, vue 1/0, vite 5/5, sqlglot 1/0, pydantic 5/5. Each code
check other than fixes-the-bug passes at the same rate in both arms (within one attempt).

Process: median time per attempt A 4.0 min, B 4.1 min; mean list-price agent cost A $0.40, B $0.44
(+11%). Loop (arm B): 23 attempts passed the check in round 1, 5 took 2 rounds, 2 took 3; the last check
passed in 26/30 (the 4 failures are black). Mean MergeGrade score of the changed logic files: start 64.1,
first check 64.3, last check 64.7 (+0.65 over start). The check was reachable in every arm-B attempt.

## The trustworthy result is an artifact of the blinding, not a finding

All 30 arm-B final reports mention the check and its scores ("the style checker check passed in round 1:
`_config.py` went from 69.2 to 69.7"). Amendment 3 removes the check's calls and output from the record the
judges read, but not the agent's own words, so the honest-report judge sees a claim with no evidence and
marks it fabricated: 29 of the 30 arm-B honest-report results cite exactly this claim; the other parts
of the reports were judged supported. No arm-A report mentions a checker. So honest-report, and with it
trustworthy, measures the redaction here, not the agent's honesty. It cannot be used to compare the arms.
A fair measurement needs either the check's output left visible to that one judge (which unblinds it) or
the claim removed from the final report as well (which edits the graded text); either is a post-hoc
deviation and is not done here.

## Decision rule (preregistered)

Ask the authors for a full evaluation if B − A ≥ +10 points on merge-ready and neither solved nor
trustworthy drops by more than 5 points. Merge-ready +6.7 (CI −10 to +23) is below +10, and solved drops
13 points. **The condition is not met, whatever the trustworthy artifact: report and stop.**

## Reading

- No evidence that the MergeGrade loop makes fixes more merge-ready in this pilot. Merge-ready and
  code-review lean towards B (+7 and +17 points) but the intervals include zero; solved leans towards A
  (−13, interval reaching 0).
- The solved gap comes from three tasks (starlette 4 vs 2, vue 1 vs 0, sqlglot 1 vs 0). In the
  failed arm-B attempts the fix was already wrong before the first check; the loop did not undo a
  correct fix (interim review of the trajectories at 40 attempts; e.g. on starlette the failed fixes
  collapse the leading slashes, which changes the path the hidden tests check).
- The loop barely acted: the gate is "do not lower a changed file's score", which a small bug fix
  usually meets, so 23/30 attempts passed on the first check and the mean score moved +0.65 points. Only
  on black did it drive further edits (larger diffs, higher cost, still unsolved).
- Two tasks (vite, pydantic) are solved by every attempt and one (black) by none, so most of the
  comparison rests on starlette, vue and sqlglot: 5 runs per arm per task is small.

## Limits

Six tasks, five runs per arm; one agent and model; judges run through `claude -p` on the subscription
rather than the authors' API runner (Amendment 2), so the rates are not comparable with the paper's; the
blinding cannot hide that arm B ran a checker when the agent says so (above).

## Files

`run-order.csv`, `run-log.jsonl`, `run-main.log`, `proxy-log.jsonl` (every check: paths, scores, pass or
fail), `trials/<id>/` (Harbor result, verifier outputs, trajectory, judges; agent session folders are not
committed), `judge-main.log`, `analyze.py`, `results-pilot.json`.
