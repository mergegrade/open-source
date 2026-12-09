# V2: does the score rise when developers refactor? — preregistration

Registered 2026-12-09, before any commit was mined or scored. Plan: Doc "유지보수성 채점기 성능
입증: 추가 실험 계획" (V2). V1 showed the engine is deterministic and drops when maintainability is
damaged by rule; V2 asks whether it agrees with real developers' own judgement: when maintainers
tidy a file without changing behaviour, does its score go up more often than when they change it
for a feature or a fix of similar size?

## Data

**Repositories:** the 28 public repositories of M2 (`../validity-study/repos.txt`), default branch,
first-parent commits from 2025-01-01 to 2026-11-28 (shallow clone since 2024-12-15).

**File changes.** A commit's changed file `F` is eligible when:
1. `F` is a scored source path (MergeGrade's rule: `.ts .tsx .js .jsx .mjs .cjs .py`, no tests,
   declarations, generated, vendored, migrations, dot-directories), not renamed in the commit;
2. `F` has 40–600 lines before, and after lines within ±20% of before;
3. lines added + deleted ≥ 10% of lines before;
4. the commit changes at most 10 files in all.
At most 3 eligible files per commit are kept (those with the most lines changed).

**Refactor commits:** subject line (first line of the message) matches
`\b(refactor|refactors|refactored|refactoring|clean ?up|cleanups?|simplif(y|ies|ied|ication)|tidy)\b`
(case-insensitive), does not match `\b(fix|fixes|fixed|bug|feat|feature|add|adds|added)\b`,
and the commit changes no test file (paths with `test`, `tests`, `__tests__` directories or
`.test.` / `.spec.` / `test_*.py` / `*_test.py` names). A refactor that keeps tests unchanged is
the closest observable stand-in for "same behaviour, better code".

**Control commits:** subject matches `^(feat|fix)(\(|:|!)|\b(fix|fixes|fixed|add|adds|added|support)\b`
and does not match the refactor pattern. Tests may change.

**Sample.** Refactor file changes are drawn at most 15 per repository, up to 200 in all (seed
20261209). Each is matched, without replacement, to one control file change from the same
repository with the nearest (a) relative line change |after/before − 1| and then (b) share of
lines changed (sum of absolute differences, a as weight 2, b as weight 1). Refactor file changes
without a control in their repository are dropped. The full mined lists and the matched sample
are committed before any scoring.

**Audit of the refactor label.** 40 refactor file changes drawn at random (seed 20261209) are
checked by an independent reviewer (Aside, run by the user) with the diff: "is this a change
that keeps behaviour and aims at clearer or simpler code?". Threshold 85%. If below:
- **Fallback (preregistered):** keep only commits whose subject begins with the conventional
  type `refactor` (`^refactor(\(|:|!)`), re-match, and report both; the audit share is reported
  with the result either way.

## Scoring

Both versions of every file change (parent and commit) are scored with the production engine,
`POST /internal/score-file`, `noCache: true`, one request at a time (V1: deterministic).
Δ = score after − score before.

## Analysis

- **Primary:** share of file changes with Δ > 0 among refactors, among controls, and the
  difference (refactor − control). 95% CI by bootstrap over commits (2,000 resamples, seed
  20261209), resampling matched pairs as units within commits.
- **Verdict:** **pass** if the refactor share ≥ 65%, the difference ≥ 15 points and the CI's
  lower bound > 0; **no effect** if the CI lies within ±5 points; otherwise **inconclusive**.
- **Secondary (no verdict):** mean Δ by group; OLS Δ ~ refactor + log(after/before lines) +
  changed-lines share + language, commit-clustered SE; the same split by language; which
  criteria rise most in refactors.

Every result is reported whatever the verdict.

## Amendments

(none yet)
