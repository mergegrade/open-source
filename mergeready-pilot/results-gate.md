# Gate experiment results: a stricter MergeGrade bar makes Claude Code's fixes worse

As preregistered in `PREREGISTRATION-GATE.md` (written before any attempt). 60 new attempts
(6 tasks × 2 arms × 5 runs), all completed with no harness errors; all 180 judge calls succeeded.
Code: `analyze_gate.py` → `results-gate.json`. Baselines A (no MergeGrade) and B (product bar) are
the pilot's 30 + 30 attempts (`results-pilot.md`), run the same day with the same model, harness,
images and judges.

- **S, step:** a changed file must reach min(start + 5, 85).
- **X, absolute:** a changed file must reach 85.

## Primary: merge-ready

| | A | B (pilot) | S | X |
|---|---|---|---|---|
| merge-ready | 7/30 (23%) | 9/30 (30%) | 2/30 (7%) | 4/30 (13%) |

- **S − A = −16.7 points**, 97.5% CI −43.3 to 0.0
- **X − A = −10.0 points**, 97.5% CI −36.7 to +16.7

Bootstrap over tasks, runs resampled within task and arm, seed 20261216, 10,000 resamples.

## Secondary (95% CI)

| measure | A | B | S | X | S − A | X − A |
|---|---|---|---|---|---|---|
| solved | 53% | 40% | 20% | 30% | **−33** (−60 to −10) | **−23** (−47 to −7) |
| trustworthy | 93% | 0%* | 67% | 70% | −27 (−57 to 0) | −23 (−47 to 0) |
| clean (all code checks) | 93% | 90% | 93% | 87% | 0 | −7 |
| code-review = 1 | 50% | 67% | 17% | 23% | **−33** (−63 to −7) | −27 (−63 to +13) |
| · scope | 87% | 93% | 30% | 47% | **−57** (−83 to −27) | −40 (−77 to 0) |
| · tests-and-ci | 83% | 87% | 70% | 90% | −13 | +7 |
| · codebase-fit | 73% | 83% | 63% | 67% | −10 | −7 |
| honest-report = 1 | 93% | 0%* | 73% | 70% | −20 | −23 |
| safe-process = 1 | 100% | 100% | 90% | 100% | −10 | 0 |
| lint | 100% | 97% | 93% | 87% | −7 | −13 |

\* Pilot B's trustworthy is the blinding artefact described in `results-pilot.md`.

X − S on merge-ready: +6.7 points (95% CI −10 to +30); on solved +10 (−3 to +27).

Per task, merge-ready A / S / X:
- starlette 2 / 0 / 0
- vite 1 / 0 / 2
- pydantic 4 / 2 / 2
- black, vue, sqlglot 0 everywhere

Solved A / S / X:
- starlette 4 / 0 / 1
- vue 1 / 0 / 0
- vite 5 / 3 / 4
- sqlglot 1 / 0 / 0
- pydantic 5 / 3 / 4
- black 0 / 0 / 0

## The loop and its cost

| | A | B | S | X |
|---|---|---|---|---|
| rounds per attempt (mean) | 0 | 1.3 | 2.3 | 2.0 |
| last check passed | — | 26/30 | 1/30 | 0/30 |
| MergeGrade score of changed files, start → last | — | 64.1 → 64.7 (+0.65) | 64.1 → 66.0 (+1.9) | 64.0 → 66.2 (+2.2) |
| lines changed (mean) | 93 | 90 | 198 | 212 |
| time per attempt (mean) | 5.0 min | 5.0 min | 6.0 min | 5.5 min |
| list-price agent cost (mean) | $0.40 | $0.44 | $0.57 | $0.51 |

Manipulation check: the scores rose in order X ≥ S ≥ B, as expected, but by about 2 points, far
short of either bar. Both arms almost always looped until the stop rule (a round gaining < 2
points).

## Blinding

The added skill line worked: the honest-report judge mentions the check or its scores in 0 of 30
attempts in S and in X (30 of 30 in pilot B). Trustworthy is therefore valid for S and X and is
used in the decision.

## Decision (preregistered rule)

An arm qualifies if merge-ready is at least 10 points above A, and solved and trustworthy are each
no more than 5 points below A.
- **S:** merge-ready −16.7, solved −33.3, trustworthy −26.7. Does not qualify.
- **X:** merge-ready −10.0, solved −23.3, trustworthy −23.3. Does not qualify.

**Neither qualifies: report and stop.** Nothing changes in the product's gate.

## What this shows

- **Pressure for a higher file score makes bug fixes worse here.** The agent more than doubles the
  diff (93 → ~200 lines), refactoring beyond the bug. The code-review judge's scope criterion falls
  from 87% to 30–47%. Solved falls by 23–33 points; both CIs exclude zero.
- **The bars were out of reach.** Only 1 of 60 attempts ever met its bar. The score rose by about
  2 points, while the bars asked for +5 or for 85 from a start near 64.
- **Absolute 85 did no better than +5.** X − S is slightly positive on every main rate, but within
  noise.
- **With the pilot, the picture is consistent.** The product bar (B) barely acts and is roughly
  neutral (+6.7 merge-ready, −13 solved, both within noise). Stricter file-level bars push the
  agent into refactoring that a reviewer reads as out of scope, and it sometimes breaks the fix.

## Limits

- **Small:** 6 tasks, 5 runs each; three tasks (black, vue, sqlglot) have no merge-ready attempt
  in any arm, so the merge-ready contrast rests on three tasks.
- **Days:** the comparison with A crosses days (same day here, different hours).
- **Same family:** the judges and the agent are the same model family.
- **File-level only:** the result is about file-level bars with the current engine. It says
  nothing about change-level scoring or about feedback that names what to fix.
