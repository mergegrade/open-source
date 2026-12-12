# E2 results: direct before/after comparison stopped at the dev phase

Preregistration: `E2-PREREGISTRATION.md` (d10929a, Amendment 1 28402e3). Stopped 2026-12-12 by the
preregistered rule (order consistency below 60%) after two of the three allowed prompt versions; the
user chose to stop rather than try a third (12-12 10:32 KST). No test-phase request was made, so the
primary analysis (E2 vs the V6 file score on test tasks) has no result.

Data: `e2-scores.jsonl`. Engine: local `wrangler dev`, `@cf/cloudflare/clef`, mergegrade-app
experiment branch. Cost about $2.16 in all.

## Setup check

| engine | scored | passed | too large (before Amendment 1) |
|---|---|---|---|
| v1 22c1450 | 30 | 30 | 7 |
| v2 989f533 | 30 | 30 | 0 |

Two identical copies are judged "about the same" every time.

## Dev phase (13 informative of 15 dev tasks, 199 runs, 171 scored in both orders; 28 runs too large)

| | v1 (22c1450) | v2 (989f533) |
|---|---|---|
| order consistency (same class −/0/+, band 0.10) | 53.8% | 36.8% |
| position bias, before_first − after_first | +0.22 (CI +0.13 to +0.34) | +0.30 (CI +0.19 to +0.41) |
| mean \|before_first − after_first\| | 0.26 | 0.32 |
| mean \|E2 change\| (mean of both orders) | 0.24 | 0.22 |
| dev concordance, E2 (reported only) | 57.8% | 56.8% |
| dev concordance, V6 file score, same runs | 67.6% | 67.6% |

v1 asked how version B compares with version A. v2 named both sides in every level, said the order
is random and asked the judge to ignore position and length; the bias grew.

## Reading

- The judge recognises identical files, but when two versions differ, which one is shown first
  moves its verdict by more than the change it reports (0.26–0.32 against 0.22–0.24). It leans
  towards the after version when after is shown second.
- On the dev tasks both prompts ranked patches about 10 points below the whole-file score.
- With this judge model, a direct two-version comparison is not usable as a grader. H1's
  "judge the change directly" route is not testable with it; the hypothesis itself is untested,
  not refuted.
