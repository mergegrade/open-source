# Grader validity: V1 (reliability) and V5 (criterion validity) — preregistration

Registered 2026-12-09, before any variant was scored or any measure computed.
Plan: Doc "유지보수성 채점기 성능 입증: 추가 실험 계획" (V1, V5). Earlier work showed the score
does not predict bugs or change cost once size is controlled; these experiments ask a narrower
question: does MergeGrade measure maintainability consistently, and do its criterion scores
measure what they are named for, beyond file size.

## V1. Reliability: retest, invariance, sensitivity

**Sample.** From `validity-study/outcomes.csv` (M2: 28 public repositories, files scored at a
commit near 2026-06-01): scored files of 60–600 lines, 50 TypeScript/JavaScript and 50 Python,
at most 5 per repository, drawn with seed 20261209 after stratifying each language by line-count
quartile (as equal as possible). Sources are fetched at the M2 commit.

**Scoring.** Production engine through `POST /internal/score-file` with `noCache: true`,
one request at a time. (noCache rewrites the cache entry for that content; these are public
files already scored for M2.)

**Retest.** Each original is scored 5 times. Measures: ICC(1,1) of the total score across the
100 files; per-file range (max − min).
- Pass: ICC ≥ 0.90 and median per-file range ≤ 2 points.

**Invariance.** Changes that leave maintainability as it is, made by tools, each scored once:
- I1 reformat: Prettier 3.10.2 `--print-width 120` (JS/TS), ruff 0.16.9 `format --line-length 120`
  (Python); if that output equals the original, width 60 instead.
- I2 reorder: the order of the longest run of adjacent top-level function declarations reversed
  (applicable only when the run has ≥ 2).
- I3 import order: the top-of-file import block sorted by line text (applicable when ≥ 2 imports
  and not already sorted).
Δ = variant score − mean of the 5 original scores.
- Pass: across all applicable variants, ≥ 95% have |Δ| ≤ 2.
- Secondary (reported, no verdict): |Δ| compared with retest deviations |single − mean of the
  other four|.

**Sensitivity.** Rule-based degradations, one per variant, each scored once. A variant is
applicable when the rule changed the file and its line count stays within ±10% of the original.
- D1 names: local variables and parameters of ≥ 4 characters renamed to v1, v2, … (scope-aware).
- D2 magic numbers: top-level named numeric constants inlined at their uses, declarations blanked.
- D3 comments: comment text removed, lines kept (blank).
- D4 swallowed errors: every catch / except body replaced by an empty handler
  (`catch {}` / `except Exception: pass`), removed lines left blank.
- D5 duplication: one function of ≤ 10% of the file's lines cloned under a new name, and the
  second half of its call sites in the file pointed at the clone.
- D6 types: TS annotations replaced by `any`, `as T` by `as any`; Python annotations removed;
  JS files without annotations are not applicable.
Target criterion (secondary): D1 naming, D2 analysability, D3 comments, D4 error_handling,
D5 dead_code, D6 types (TS) / types (Py).
- Per rule, with ≥ 15 applicable files: pass if ≥ 80% of variants have Δ < 0 and the mean Δ's
  95% t CI is below 0. Fewer than 15: "insufficient", not a failure.
- Secondary: whether the target criterion's mean drop is the largest of the eight LLM criteria.

**V1 verdict.** Reliable if retest, invariance and ≥ 5 of the 6 rules (excluding insufficient
ones from the denominator) pass. Every part is reported whatever the verdict.

## V5. Criterion validity (convergent and discriminant)

**Data.** All 1,610 M2 files with criterion scores (`validity-study/criteria.csv`, rubric
2026-12-01), sources fetched at the M2 commit. No new scoring.

**Independent measures**, computed by rule from the source, each paired with a criterion:
| criterion | measure | expected sign |
|---|---|---|
| analysability | maximum indentation depth of code lines | − |
| naming | share of declared identifiers of 1–2 characters (excluding i, j, k, _, e, x, y) | − |
| comments | comment lines / non-blank lines | + |
| error_handling | dummy or log-only handlers / handlers (files with ≥ 1 handler; H4 rules) | − |
| dead_code | duplicated lines % (jscpd, min 5 lines / 50 tokens, within the file) | − |
| types | TS: `any` per 100 lines; Python: share of `def` parameters annotated | − / + |

**Analysis.** Partial Spearman ρ between each criterion score and its measure, controlling for
log(lines) (rank residual method). Discriminant reference: mean |partial ρ| of the same measure
with the other seven LLM criteria.
- A pair passes when the partial ρ has the expected sign, |ρ| ≥ 0.40, its 95% bootstrap CI
  (1,000 resamples by file, seed 20261209) excludes 0, and |ρ| exceeds the discriminant reference.
- Pairs with fewer than 50 files carrying the measure are "insufficient".
- V5 verdict: valid if ≥ 4 of the sufficient pairs pass; weak if 2–3; not shown if ≤ 1.

cohesion and testability have no rule-based counterpart here and are not tested.

## Amendments

(none yet)
