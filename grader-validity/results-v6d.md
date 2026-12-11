# V6d results: scoring only the changed code passes the size test but ranks patches worse

As preregistered in `V6D-PREREGISTRATION.md` (commit 06fff60, before any changed-code score).
Engine: mergegrade-app `claude/project-thread-slp3yq` commit 8fe0ee7 under `wrangler dev` on the
Mac mini (local D1 and queue, Workers AI remote, `@cf/cloudflare/clef`). Production was not changed
or called. Code: `v6d-score.mjs` → `v6d-scores.jsonl` (scores only); `v6d_analyze.py` →
`results-v6d.json`, log `v6d-analyze.log`.

- **Setup check:** 30 of 30 files reproduced their V6 score.
- **Scored:** 1,237 runs in both modes. 2 runs were dropped because their reviewed file has no
  change against the before file.
- **Cost:** 2,508 requests, 17.8M input tokens, about **US$4.28**, 42 minutes.

## All pairs (91 tasks, 2,847 pairs)

| mode | concordance (95% CI) | V6 primary: OR per 10 pts (95% CI) | size-matched (CI, 1,480 pairs) | within-task ρ with log(lines) |
|---|---|---|---|---|
| file (reference, = V6c llm_only) | **0.612** (0.564–0.661) | 1.04 (0.48–2.23) | **0.580** (0.534–0.632) | −0.16 |
| **change** (primary) | 0.544 (0.500–0.585) | **1.71 (1.14–2.59)**, p = 0.010 | 0.519 (0.476–0.564) | −0.19 |
| excerpt | 0.560 (0.514–0.609) | 1.23 (0.78–1.96) | 0.553 (0.501–0.608) | −0.09 |

Paired difference in concordance against file, same pairs, bootstrap over tasks:

| subset | change − file | excerpt − file |
|---|---|---|
| all | **−0.069** (−0.119 to −0.019) | −0.052 (−0.097 to −0.004) |
| 1 | −0.070 (−0.151 to +0.012) | −0.042 (−0.116 to +0.027) |
| 2a | −0.073 (−0.149 to +0.002) | −0.033 (−0.097 to +0.032) |
| 2b | −0.158 (−0.250 to −0.069) | −0.104 (−0.184 to −0.031) |
| 3 | −0.062 (−0.128 to −0.004) | −0.075 (−0.144 to −0.005) |

## V6b subsets

Concordance (95% CI) / OR per 10 points (95% CI) / verdict (signal holds, beyond size):

| subset | file | change | excerpt |
|---|---|---|---|
| 1 | 0.642 / 7.5 (1.7–34) / yes, yes | 0.572 (0.498–0.647) / 2.9 (1.6–5.4) / **no**, yes | 0.600 / 2.4 (1.2–5.0) / yes, yes |
| 2a | 0.650 / 12.0 (2.8–50) / yes, yes | 0.577 (0.506–0.651) / 3.0 (1.7–5.4) / yes, yes | 0.617 / 3.3 (1.6–6.8) / yes, yes |
| 2b | 0.675 / 0.61 (0.13–2.8) / yes, yes | 0.518 (0.428–0.615) / 0.76 (0.32–1.8) / **no, no** | 0.572 / 0.59 (0.21–1.6) / no, no |
| 3 | 0.620 / 31 (1.2–791) / yes, yes | 0.558 (0.448–0.674) / 1.19 (0.42–3.4) / **no, no** | 0.545 / 1.85 (0.54–6.4) / no, no |

## Readings (preregistered, applied literally)

- **Pass (change): met.** OR 1.71 ≥ 1.25, CI lower bound 1.14 > 1, 91 informative tasks ≥ 50. By the
  preregistered rule, changed-code scoring separates approved patches beyond size, and it is the
  engine change to prototype for pull requests (PR comment and gate shown as a mock-up first).
- **Less tied to length: not met.** |ρ| = 0.19 for change, above 0.10 and above file (0.16).
  excerpt meets it (0.09).
- **Not worse: not met.** change − file = −0.069, CI lower bound −0.119, below −0.03.
- **excerpt (secondary):** inconclusive on the primary test (OR 1.23, CI 0.78–1.96). It is less tied
  to length, but it is also worse than file on concordance.

## What this means

The preregistered primary passes, but the other two readings point the other way. The change score
carries information about approval that the size covariates do not, and that information is what
the conditional logit picks up. Yet as a ranking it is worse than the file score:

- concordance falls by 7 points (0.61 → 0.54);
- on size-matched pairs it is near chance (0.52);
- it loses the V6b signal in the subsets meant to isolate maintainability (2b 0.52, 3 0.56).

Descriptive, not preregistered: the change score spreads runs of a task further apart than the
file score (mean within-task SD 3.0 vs 1.6 points). "Per 10 points" is therefore a smaller step in
change mode, and the two ORs are not on the same scale. Per within-task SD the change OR is about
1.17, the file OR about 1.01.

Taken together: asking the judge about the changed code alone does not, in this form, give a
better grader than the whole-file score. The preregistered pass is real but narrow, and the costs
in ranking (all pairs and the maintainability subsets) are larger than the "not worse" margin set
in advance. A PR mock-up can follow the rule. Shipping change-mode scoring in its present form
is not supported.

## Limits

- **Same benchmark:** same benchmark, judges and caveats as V6, V6b and V6c.
- **One prompt wording:** the change mode is one wording of the scope instruction.
- **Partial diff:** the diff covers only the reviewed file, not the rest of the patch.
- **Weights:** weights were kept at production values, which V6c found to favour the criteria
  that follow length.
