# Defect study: preregistration (2026-12-07)

Written and committed **before** any ground truth was collected or any method was run. Thresholds
below are not changed after results are seen; a change gets a dated note here saying why.

Design doc (Korean): "루브릭으로 결함 잡기: 아이디어와 실험 설계".

## Why

The MergeGrade file score does not predict later bug fixes once file size and prior activity are
controlled (validity study M2/M2b, H1–H6, M2c). This study tests **new** criteria that judge what a
pull request's changed lines can break, not how a whole file looks.

## Ground truth

- **Pool:** the merged, non-bot pull requests of M2c (`../validity-study/prs.csv`): 25 public
  repositories, merged in the 90 days after 2026-06-01. Every one has had at least 90 days for a fix.
- **G1, real bug-inducing pull requests:** SZZ by line content (`szz.mjs`). A later commit on the
  same file whose subject matches `fix|bug|revert|hotfix` (not typo/docs/lint/format) and that
  removes a significant line (≥8 characters, not an import, comment or punctuation) the pull
  request added is a *candidate*. Each candidate is judged (`labels.csv`: `bug` or `not`) from the
  fix message and patch: `bug` only when the fix corrects wrong behaviour that the matched lines
  caused. Claude judges every candidate with a one-line reason; the owner re-judges 10 at random.
- **Label quality gate:** of 40 random `bug` verdicts, at least 85% must hold up on a second,
  independent reading. Below that, only fixes linked to an issue labelled bug are kept.
- **Clean pull request:** no candidate at all (no fix commit touched its lines up to the run date).
  A pull request whose only candidates were judged `not` is left out of G1.
- **G2 (injected pairs) and G3 (before/after-fix pairs)** are built later for E1; their rules will
  be added here before E1 runs.
- **Split:** 8 repositories (chosen at random with seed 20261207 once G1 exists) for prompt
  development, the other 17 for the single test run.

## E3: behaviour change without a test change (idea D4, rule only)

- **Flag:** the pull request changes at least one significant line in a non-test source file and
  changes no test file (`untested.mjs`).
- **Units:** labelled pull requests (bug or clean) that change logic in at least one source file.
- **Primary test:** logistic regression of bug on flag, log(1 + changed lines), log(1 + changed
  files), insider author and repository indicators (repositories with both outcomes).
- **Reading:** OR ≥ 1.5 and p < 0.05 → supported, to be confirmed on 25 new repositories; OR < 1.2
  → stop; otherwise inconclusive. All repositories are used (E3 has no prompt to tune).

## E1/E2/E5 (later, same ground truth)

Primary metrics on the 17 test repositories: precision (a finding matches the ground-truth file,
±5 lines and cause), recall, share of clean pull requests with any finding, cost per pull request.
Every method must beat, at the same number of flagged pull requests, (a) "flag the largest diffs"
and (b) a logistic model of size and prior activity (McNemar, p < 0.05).

- **E1 pass:** paired accuracy on G2 ≥ 70%; on G1 precision ≥ 0.60 and recall ≥ 0.30; beats both
  baselines. **Stop:** G2 paired accuracy < 55% after three prompt versions, or G1 recall < 0.15.
- **E2 pass:** precision +15 points or more, recall loss ≤ 10 points, clean-PR flag rate halved.
- **E5 pass:** recall +10 points or more at ≤ 5 points precision loss. Repository bug memory is
  built only from fixes before 2026-06-01.

Results are recorded whatever they show.
