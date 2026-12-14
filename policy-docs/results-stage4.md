# Stage 4 results: R5 (do a document's maintainability rules change the code an agent writes)

2026-12-14. Preregistration: `PREREGISTRATION-R5.md` (a2381dd, before any run or task check).
Numbers: `results-r5.md`, `results-r5.json` (`r5_analyze.py`, run in the cloud on the Mac's files).

## Verdict

**None.** The preregistration needs 15 confirmed violations without the rules; there were 7.
Agents rarely broke the documents' rules in either condition, so a 30% drop could not be told
from noise.

| | With the rules | Without the rules |
|---|---|---|
| Runs | 30 | 30 |
| Confirmed violations (both labellers) | 4 | 7 |
| Runs with at least one confirmed violation | 4 | 6 |
| Violations by either labeller | 9 | 17 |
| Tests pass | 30 of 30 | 30 of 30 |
| Type check passes | 30 of 30 | 30 of 30 |
| Added lines (all runs) | 1,591 | 1,650 |
| MergeGrade score of changed files (mean) | 66.9 | 66.8 |
| List price per run (mean) | US$0.251 | US$0.231 |
| Line-pattern matches on added code lines | 0 of 1,503 | 0 of 1,563 |

- Reduction in confirmed violations 42.9%, 95% interval −100.0% to 87.5% (bar: 30% with the lower
  bound above 0). Leaving out one repository, the smallest reduction is 20.0%.
- By task: fewer violations with the rules 4, the same 24, more 2.
- By repository (with / without): firebase-tools 1 / 3, Archon 1 / 2, actual 0 / 2,
  canvas-editor 2 / 0, betaflight-app 0 / 0, folia-major 0 / 0.
- Descriptive only: counting what either labeller flagged, 9 against 17, a reduction of 47.1%
  (11.1% to 73.3%). This count was not the preregistered one and carries no verdict.
- Out of 1,306 (diff, rule) cells the labellers agreed on 11 violations and disagreed on 15
  (positive agreement 59.5%, kappa 0.59).

## What it does and does not say

- The direction is the expected one (fewer violations with the rules) in both the confirmed and
  the either-labeller count, but on 4 against 7 events.
- The clearer finding is the base rate: without any written rule, an agent working in these
  repositories broke a confirmed rule in 6 of 30 changes, 7 times in 653 rule readings. The code
  base and the rest of the document already carry most of what the rules say.
- Nothing measurable was lost or gained otherwise: every run passed its tests and the type check,
  the MergeGrade score of the changed files is the same (66.9 and 66.8; mean paired difference
  +0.1), and the rules cost about US$0.02 more per run.
- The violated rules are about types (4 of 11), readability and size (3), nullable handling (2,
  both with the rules, canvas-editor), naming (1) and function style (1).

## What happened on the way (all before the first main run)

- Repositories: of the pool in order, tambo, expect and kana-dojo had no task candidate;
  social-app was skipped (its install needs a Node version the Mac does not have); betaflight-app,
  Archon, firebase-tools, folia-major, actual and canvas-editor qualified. 7 examined, 31 minutes.
- Three sets of task-check results were voided and redone, none committed: checks made while the
  Mac's disk was full; check snapshots without a git repository (one repository's test config calls
  git); dependencies linked as one folder, which made workspace packages read the install's copy
  instead of the tree under test (now linked entry by entry).
- Run script fixes after its first commit and before the task check that counted: disk guard, one
  install per repository, no write or delete through a symbolic link, scoring from the git index,
  outside repositories' `.claude/settings*.json` dropped from run snapshots (none of the six had
  one), and a run now needs the local engine instead of leaving the score empty.
- The first launch of the 60 runs was held by the Mac's permission check until the owner approved
  it. The run script did not change during the runs.

## Deviations and limits

- Archon ran on bun 1.2.17; the repository asks for 1.4.5. Both conditions used the same bun, and
  its five tasks passed the task check.
- The Claude Code labeller's list price was not recorded (`r5_measure.label_with` drops it). From
  the dry run it is about US$1.5 to 3 for 60 calls, an estimate.
- Mac time was shorter than planned: 80 minutes for the 60 runs (45 reinstalls included), 7 minutes
  for 120 labelling calls. Agent list price US$14.47, engine about US$0.24.
- The limits named in the preregistration hold: one model, six repositories, rules read from the
  diff alone, tests given, conventions visible in the code in both conditions.
- A larger run would need about twice the events to reach the 15-violation floor, so roughly 60 to
  70 tasks, or tasks chosen where rules bite (larger changes, new files). That would be a new
  preregistration.

## Where the study stands

1. Are the documents common? Yes (R1).
2. Do they carry maintainability rules? Original verdict none; amended (post hoc) yes (R2).
3. Are they chosen instead of tools? Sample A amended yes; sample B no verdict (R3).
4. Are they used? Almost never cited in review (R4a); before/after no verdict (R4b).
5. Do they change an agent's code? No verdict: too few violations either way (R5).
