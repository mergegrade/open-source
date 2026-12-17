# Check C: development stop (2026-12-17)

The preregistration (SLOPC-PREREGISTRATION.md, 75c0b56) says: if development location recall is under 30% or the
development negative flag rate is over 10%, stop and report without running evaluation. Both conditions hold in
every one of the 12 development configurations, so check C stops here. Nothing was frozen and the evaluation split
(slopc-eval-targets.csv) was never run or judged.

## What ran

- Targets: slopc-dev-targets.csv, 57 PRs (19 positive, 38 negative drawn with seed 20261222), all 57 ok (5fc2fef).
- Candidates: slopc-run-dev-pairs.csv, 4,323 rows, 4,284 distinct pairs.
- Judge: Claude Code CLI on the Mac, claude-haiku-5-5, isolated command (slopc_judge.py default), three batches
  (c6fb86c, 4ba4602, af12cf6). Every distinct pair has a verdict: no 3,835, partly 427, yes 22 (21 with a call
  that names the candidate and fits its parameter count). Median 2.4 s a call.
- Deviation from the design, decided during development: besides new functions, "block" units (5 or more added
  lines inside an existing function) were checked, because one positive comment sat inside an existing function.
  It did not change any result: function-only and function+block give the same recall.

## Results (slopc-dev-configs.md)

Location recall over the 17 located function comments is 3/17 = 18% [6%, 41%] in every configuration.
Negative flag rate is 4/38 = 11% (K 3 or 5) or 5/38 = 13% (K 10). Lift 1.3 to 1.7. p95 time per PR 29 to 101 s.

## Why (slopc-dev-diagnosis.md, K 10 with API candidates and blocks)

- 3 flagged correctly (prefect#20029, ripple#660, vscode-pull-request-github#7859).
- 7 the judge answered only "partly" for the pair the maintainer meant or a close one.
- 4 no unit covers the comment line (a .github script, a test file, a migration body, a test-support class).
- 2 every candidate pair was "no".
- 1 the judge said yes but wrote a call to a function that was not the candidate (wordpress-playground#2819).
- Flagged negatives: 5 of 38, mostly sibling code the maintainers left alone (camunda test brokers and schedulers,
  appdotbuild-agent helpers) and one generated bundle (iframe-resizer js-dist).

## Exploration only (not a preregistered rule)

Accepting "partly" with any call gives location recall 11/17 = 65% but flags 21/38 = 55% of negatives, so the
judge's "partly" does not separate maintainers' reuse requests from ordinary PRs either.
