# V6e results: scoring every file a patch touches does not separate approved patches better than one file

This follows `V6E-PREREGISTRATION.md`: commit 7b94d7b, path checks in 0e922bd and ff8787b, all made
before any multi-file score existed.

**Engine.** mergegrade-app `main` at 1f7ecba, run locally with `wrangler dev`. Production was not
called. The engine check passed: 30 of 30 V6 reviewed files reproduced their V6 score within 0.1
points.

**Code and data.**
- `v6e_prepare.py` → `v6e-files.csv`
- `v6e-score.mjs` → `v6e-scores.jsonl` and `v6e-groups.csv`
- `v6e_analyze.py` → `results-v6e.json`

**Run.**
- **Requests:** 3,004 after files, 469 before files, 15 group files and 30 check files. Another
  1,170 after files and 97 before files reused their V6 scores (same path and same content).
- **Cost:** 2026-12-13 01:12–02:11 KST, about one hour, one request at a time. The run cost
  **US$4.99** in all, under the US$10 cap.

## Coverage

| | count |
|---|---|
| runs with a patch | 1,258 |
| left out by the 80% coverage rule | 36 (29 unresolved, 7 resolved) |
| left out because V6 has no score for the reviewed file | 2 |
| **analysis set** | **1,220 runs, 97 tasks** (90 informative, 1,141 runs) |
| touched files: scored / too long / deleted / not source | 4,902 / 80 / 204 / 169 |
| generated or vendored, fetch failed, apply failed | 0 / 0 / 0 |
| runs whose every source file was scored | 1,203 |

**Scored files per run:**

| files | runs |
|---|---|
| 1 | 277 |
| 2 | 199 |
| 3 | 289 |
| 4 | 146 |
| 5–6 | 143 |
| 7–10 | 100 |
| 11 or more | 66 (at most 28) |

## Primary (preregistered)

The model is a conditional logit by task,
`resolved ~ patch/10 + log(touched_after_lines) + log1p(changed_lines_total)`, on 90 informative
tasks and 1,141 runs.

| | OR per 10 points (95% CI) | p | reading |
|---|---|---|---|
| **patch** | **1.99 (0.955–4.14)** | 0.066 | **inconclusive** |
| file (V6's reviewed file, same model and set) | 1.55 (0.867–2.78) | | for reference |

## Key secondary: patch against the single file, same pairs

| subset | tasks | patch concordance (CI) | file concordance (CI) | patch − file (95% CI) |
|---|---|---|---|---|
| **all** | 90 | 0.588 (0.539–0.639) | 0.610 (0.562–0.658) | **−0.022 (−0.074 to +0.030)** |
| 1: unanimous rejects | 68 | 0.620 (0.540–0.694) | 0.635 | −0.016 (−0.105 to +0.062) |
| 2a: not a substantive improvement | 70 | 0.630 (0.555–0.704) | 0.642 | −0.011 (−0.101 to +0.072) |
| 2b: no behaviour or regression flag | 49 | 0.568 (0.456–0.677) | 0.679 | **−0.111 (−0.221 to −0.001)** |
| 3: single-file patches (check) | 23 | 0.629 | 0.629 | 0.000 (−0.003 to +0.003) |

- **Better than the single file:** no. The CI lower bound is not above 0.
- **Not worse:** not shown. The CI lower bound, −0.074, is below −0.03.
- **Subset 2b:** this is the subset where the single file did best in V6b. Here the patch score is
  worse than the file by 11 points.
- **Subset 3:** the check behaves as expected. Patch and file coincide when the patch touches one
  file.
- **Conditional logit for patch in subsets 1 and 2a:** OR 10.6 (3.0–37.7) and 10.4 (3.0–36.0).
  This matches the size the single file had there in V6b (7.3 and 12.5).
- **Conditional logit for patch in subset 2b:** OR 0.85 (0.24–2.98).

## Every score (all informative tasks, 2,820 pairs; size-matched: 1,095 pairs)

| score | concordance (CI) | size-matched (CI) | OR per 10 points (CI) | within-task ρ with log(touched lines) |
|---|---|---|---|---|
| patch | 0.588 (0.539–0.639) | 0.607 (0.548–0.663) | 1.99 (0.955–4.14) | −0.151 |
| patch_mean | 0.568 (0.517–0.622) | 0.606 (0.546–0.662) | 1.57 (0.883–2.80) | −0.052 |
| patch_min | 0.544 (0.494–0.595) | 0.572 (0.513–0.627) | 1.88 (1.03–3.41) | −0.446 |
| patch_change | 0.607 (0.556–0.659) | 0.575 (0.518–0.632) | 1.89 (0.767–4.67) | +0.027 |
| patch_nontest | 0.584 (0.535–0.636) | 0.605 (0.548–0.658) | 1.86 (0.902–3.85) | −0.181 |
| file (reference) | 0.610 (0.562–0.658) | 0.570 (0.515–0.627) | 1.55 (0.867–2.78) | +0.141 |

- **Less tied to length:** patch is not. |ρ| = 0.151, which is not below the preregistered 0.10.
  patch_mean (−0.05) and patch_change (+0.03) are below 0.10, but neither passes its own test.
- **patch_min:** its OR CI stays above 1, but it is a secondary score. It cannot replace the
  primary, and its concordance is the lowest of all.
- **Size-matched pairs:** on these pairs patch scores 0.607 against the file's 0.570. This is
  descriptive only; no paired difference was preregistered for it.

## Group scoring (exploratory, TS/JS only)

- **Runs:** 89 TS/JS runs. 15 of them had a split-out group, scored as one file.
- **Pairs:** only 7 informative tasks and 246 pairs.
- **Result:** concordance 0.657 (0.472–0.845), OR 2.46 (0.60–9.99). This is too small to read
  either way.

## Reading (as preregistered)

- **Pass:** no. The primary is **inconclusive**: OR 1.99, with a CI from 0.955 to 4.14.
- **Better than the single file:** no.
- **Not worse:** not shown.

So the preregistered decision is:
- **Looking at more files does not fix the length problem.** The patch-level score ranks approved
  patches no better than the reviewed file alone, by −2.2 points (CI −7.4 to +3.0). Among runs
  with no behaviour flag it ranks them worse.
- **Keep the single-file score.** Patch-level scoring is not proposed for the product.
- **This points to the file-by-file absolute score itself (H1/H2).** It does not matter which file
  is looked at.

## What this means

- **Moved code is not the source of the length effect in the benchmark.** Counting moved code where
  it lands changed little, and adding the other touched files did not recover the judges'
  preference.
- **Averaging dilutes the reviewed file.** Averaging whole-file scores over a patch mixes the
  reviewed file with files the patch barely touched. Most of their score comes from code the patch
  did not write. The patch-level score is mostly a score of the files, not of the change.
- **The open problems stay as they were:**
  - H2: an absolute per-file score cannot resolve a patch's small improvement;
  - the score follows length.

  E2 tested a direct before/after comparison as a fix for H2, but it failed on order consistency.
  T1 tested deterministic checks, but they showed no gain. Neither is resolved by this result.

## Limits

- **Standard:** three LLM judges, not people.
- **Languages:** everything except TS/JS goes through the research path.
- **Grouping:** it covers only 15 runs.
- **Too-long files:** 80 files were too long to score. They are left out, and 36 runs fell under
  80% coverage.
