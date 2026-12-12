# E2: does judging the change directly beat the whole-file score? (preregistration)

Written 2026-12-12 KST, before any comparison judgment exists. The user started this step on
2026-12-12 09:40 KST ("시작", after the plan in the Claude Doc "유지보수성 채점기의 본질적 문제:
가설과 검증 계획" and `HYPOTHESES-2026-12-12.md`). Known when writing: V6, V6b, V6c, V6d and W6
results. Not known: any judgment from the comparison mode below.

## Why

The hypothesis under test (H1 in the Doc): review asks whether a change made the code better, but
the grader scores one file on an absolute scale and compares two absolute scores. Within a task the
file scores of different patches differ by little, and once file length and patch size are adjusted
for the V6 file score separates approved from rejected patches no better than chance (V6c llm-only
OR per 10 points 1.04, 0.48–2.22). Scoring only the changed code (V6d) passed the size test but
ranked patches worse (54.4% vs 61.2%). E2 asks the same judge to compare the before and after
versions of the reviewed file directly.

## Engine (fixed now)

mergegrade-app branch `claude/project-thread-slp3yq`, commit 22c1450 ("Research: compare before
and after on the operator endpoint (E2 experiment, not for merge)"), run on the Mac with local
`wrangler dev` (Workers AI binding, same model `@cf/cloudflare/clef`). Production is not changed or
called. `POST /internal/compare-file {path, before, after, order, languageName?}`:

- The judge's state holds `version_a` and `version_b`. For each of the eight judged criteria
  (the production question plus its top anchor as "Good looks like"), five levels: B clearly
  worse / somewhat worse / about the same / somewhat better / clearly better than A.
- `order` `before_first` shows before as A; `after_first` shows after as A. The engine turns the
  probability-weighted level into an after-minus-before change, −2 to +2 per criterion, and a
  weighted mean with the production weights (cohesion 3, analysability 3, naming 2,
  error_handling 2, types 2, testability 2, comments 1, dead_code 1).
- `languageName` as V6 (`v6-score.mjs`). Before plus after over 180,000 characters, or input cut
  at 64,000 tokens, is unscored.

Prompt wording may change only in the dev phase below, at most 3 versions; the version used for
the test phase is the commit recorded in `e2-scores.jsonl` (`engine` field) and in an amendment
committed before the first test request.

## Data and split (fixed now)

V6's scored runs (`v6-scores.jsonl`, status scored, 1,239 runs, 91 tasks with both resolved and
unresolved runs). Before file `before/<task>/<reviewed_file>`, after file
`after/<model>/<task>/<reviewed_file>` in the local GoodCodeBench data (never committed).

- A run whose after file equals its before file byte for byte gets change 0 without a request.
- Dev tasks: the first 15 of the informative tasks (both resolved and unresolved scored runs),
  sorted by task id and shuffled with seed 20261213 (`seeded` in `v6d-score.mjs`). Test tasks:
  every other task. Dev results are reported but never enter a test-phase decision.

## Steps and stop rules

1. **Setup check** (30 dev-task after files, seed 20261213, sent as both before and after, order
   `before_first`): at least 27 of 30 must come back with every criterion |change| ≤ 0.25 and
   weighted |change| ≤ 0.10. Otherwise stop and report; no further requests.
2. **Dev phase**: every dev-task run in both orders. **Order consistency** = share of runs whose
   two orders put the weighted change in the same class (below −0.10 / within ±0.10 / above
   +0.10). Choose the prompt version with the highest order consistency (ties: the earlier
   version); dev concordance is reported but is not a criterion. If the chosen version's order
   consistency is below 60%, stop: the comparison mode is too position-driven to test.
3. **Test phase**: every test-task run in both orders with the frozen prompt. The run's E2 score
   is the mean of its two orders' weighted changes. A run counts only if both orders are scored.

Cost cap: $25 for all phases together (the Mac stops at the cap and reports).

## Primary analysis (test tasks only)

Within-task pair concordance (resolved vs unresolved runs of the same task, ties ½, bootstrap over
tasks, seed 20261215, 2,000 resamples), exactly as `v6_analyze.py`.

- **Comparison with the whole-file score**: paired difference E2 minus V6 file score (`after`) on
  the same pairs (`paired_difference` in `v6d_analyze.py`).
  - better: CI lower bound > 0
  - not worse: CI lower bound > −0.03
  - worse: otherwise
- **Beyond size**: conditional logit by task, `resolved ~ z + log(after lines) + log1p(changed
  lines)`, where z is the E2 score divided by its pooled within-task standard deviation.
  - pass: OR per SD ≥ 1.25 and CI lower bound > 1
  - The V6 file score is fitted the same way, per within-task SD, on the same runs, for comparison.

**Readings.**
- "Better grader" = better and beyond size both pass.
- "Size-robust but not better" = beyond size passes, comparison not.
- "No gain" = neither passes.

## Secondary (reported, no decision)

- Subsets as V6b on test tasks: (1) unanimous, (2a) non-substantive, (2b) no behaviour flag,
  (3) single-file patches.
- Per-criterion concordance of the E2 change.
- Position bias: mean of (before_first − after_first) weighted change, with its bootstrap CI over
  tasks, and order consistency on test tasks.
- Within-task Spearman of the E2 score with log after lines.
- Static baselines on the same pairs (best Lizard/Pygments delta), as V6.
- If E1 has finished: the comparison mode on E1's original vs S1-main pairs, the share judged
  about the same (|weighted| ≤ 0.10). This shows whether the comparison mode is fooled by moving
  code.

## Files

- `e2-score.mjs`: phases `check`, `dev` and `test`; writes `e2-scores.jsonl` (key, phase, order,
  engine, status, per-criterion changes, weighted, inputTokens, ms). Sources are never written.
- `e2_analyze.py <data> <frozen engine>`: writes `results-e2.json` and `results-e2.md`. The E1
  moved-code check above is added to it by an amendment once E1 has finished.
- Tests: `node --test e2-score.test.mjs` (task split, change classes) and
  `uv run --with statsmodels --with pandas --with scipy --with pytest python3 -m pytest e2_analyze_test.py`
  (order pairing, order consistency, setup check, pooled within-task SD, readings).
- Nothing from the GoodCodeBench data (patches, sources) is committed.

## Amendment 1 (2026-12-12 KST, after the setup check, before any dev or test request)

The setup check (commit bad4ef1) drew 30 dev-task after files without asking whether each fits the
compare endpoint as two copies. 7 of the 30 (files of about 3,600 lines) were over the 180,000
character limit and came back `too_large`, unscored; the other 23 were scored and all 23 passed.
By the rule as written (27 of 30) the run stopped.

Known when writing this: those counts (23 scored, 23 passed, 7 too large). Nothing from the dev or
test phase exists.

Change: the setup check draws its 30 files, in the same seeded order (seed 20261213), only from
files that fit as both versions (2 × after ≤ 180,000 characters). Files that do not fit are
unscored in every phase anyway (see Engine), so the check now samples the same population the
analysis uses. The rule stays 27 of 30 scored. The 23 rows already scored are reused (the script
resumes by key); the next 7 fitting files in seeded order are added. The 7 `too_large` rows stay in
`e2-scores.jsonl` and are reported apart. Not chosen: judging the 23 alone against a share
threshold, since that would set the bar after seeing the result.

Also added, as the preregistration allowed once E1 finished: the comparison mode is asked about
E1's original vs S1-main pairs (secondary, no decision). Its script is added before those requests
are sent.
