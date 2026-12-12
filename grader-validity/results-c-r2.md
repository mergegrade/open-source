# C round 2 results: the changed import-cycle check passes C1, C2, C3 and C5

This round follows Amendment 3 in `C-PREREGISTRATION.md` (1758354).
- **Analyzer:** mergegrade-analyzer `7176e9f`. It changes three things: the base commit is fetched at depth 1, the check has a 25 s budget, and `?query`/`#fragment` endings are dropped from relative imports.
- **Sample:** new, with seed 20261218 and every repository of round 1 left out. It was committed as 9cbc03d before any C3 or C2 run.
- **Unchanged:** the pass marks and the review rules.
- **Cost:** offline, $0, no production calls.

**Verdict: all four pass.** By Amendment 3's decision rule, stage 3 may start, with the comment mockup first.

| | pass mark | round 2 | verdict | round 1 |
|---|---|---|---|---|
| **C1** recall on E1 splits | ≥ 95% of 35 mutual pairs | 35 / 35 (100%) | **pass** | 35 / 35 |
| C1 false alarms on controls | 0 | 0 over 169 runs | | 0 |
| C1 cycle on "not mutual" pairs | ≤ 1 | 0 of 12 | | 0 |
| **C2** agreement with ESLint import-x / grimp | ≥ 90% of compared files | 520 / 551 (94.4%), κ 0.66 | **pass** | 92.7%, κ 0.71 |
| C2 unexplained disagreements (f) | ≤ 2% | 0 | | 1 |
| **C3** flag rate on ordinary merged PRs | ≤ 5% | 1 / 300 (0.33%) | **pass** | 0.33% |
| C3 false cycles | ≤ 1 | 0 of 1 | | 0 of 1 |
| C3 errors | ≤ 5% | 0 / 300 | | 0 |
| **C5** check time, checkout excluded | median ≤ 5 s and max ≤ 30 s | median 2.7 s, max **7.4 s** | **pass** | 3.3 s, 112 s |

## C1

The check was rerun with the new analyzer against the same labels (`c1-labels.csv`). The results are identical to round 1:
- all 35 mutual pairs were found;
- none of the 12 pairs that are not mutual was reported;
- there were no new cycles and no errors in the 169 control runs.

## C3: the new sample

- **Sample:** 300 PRs, 100 per group, from 77 repositories. None of them was in round 1's sample.
- **Results:**
  - 0 errors.
  - 28 runs ended `incomplete` (round 1: 14). Every one reached the 300-file limit; none reached the 25 s budget. The slowest incomplete run took 6.3 s.
- **One PR flagged:** siyuan-note/siyuan#21715 (TypeScript), with one cycle through four files. It was reviewed as **true** (`c3-review-r2.csv`).
  - **The cycle at head:** `tableControl.ts:62 → tableViewportHeight.ts:2 → wysiwyg/transaction.ts:38 → menus/protyle.ts:16 → tableControl.ts`. All of these are top-level value imports.
  - **What the PR adds:** `tableViewportHeight.ts` is new, so two of the edges are new.
  - **Before the PR:** the other three files were already on a three-file cycle at the merge base, and the PR extends that cycle through the new file.

## C2: the first 40 PRs per group of the new sample

- **Scope:** 120 PRs and 551 compared files. In another 65 files the other tool gave no answer: 60 were reported as "not in a package" (53 of them Python), and 5 were JavaScript files ESLint could not parse.

| group | files | agreement | κ | ours in a cycle | theirs in a cycle |
|---|---|---|---|---|---|
| TypeScript | 198 | 100% | 1.00 | 20 | 20 |
| JavaScript | 205 | 99.5% | 0.94 | 9 | 8 |
| Python | 148 | 79.7% | 0.26 | 7 | 37 |

The 31 disagreements fall into two categories (`c2-review-r2.csv`).
- **(a) 30, all Python. grimp counts imports inside function bodies; we don't.**
  - The 30 come from 6 repositories, including hackingtool (17 files), browser-use, fastapi and headroom.
  - Each review note names the function-level edge or edges on grimp's chain, with line numbers.
  - With every import that appears only inside a function body removed from grimp's graph, none of the 30 files is on a cycle of at most 8 modules.
- **(e) 1: meteor/meteor#15091 `tools/meteor-services/auth.js`. We report a cycle; ESLint doesn't.**
  - The cycle is a real top-level CommonJS cycle: `auth.js:5` requires `../utils/http-helpers.js`, and `http-helpers.js:11` requires `../meteor-services/auth.js`.
  - `import-x/no-cycle` with `commonjs: true` still skips dependencies that are not ES modules. A probe confirmed this: a two-file `require()` cycle gives no cycle in that rule, while the same pair written with `import`/`export` gives one.
  - So the other tool missed it, and our answer is the right one.
- **(f):** none.

## C5: speed (from the C3 runs)

- **Time spent in the check** (`importCycles`, checkout excluded):
  - median **2.7 s**; p75 4.2 s, p90 5.4 s, p95 6.1 s;
  - maximum **7.4 s** (apache/superset#47384, 231 files).
  - 40 of 300 runs took over 5 s. None took over 25 s, so the budget was never used.
- **Checkout:** median 2.0 s, maximum 7.2 s.
- **By group, median / max:** TypeScript 3.3 s / 7.1 s, JavaScript 2.4 s / 6.7 s, Python 2.6 s / 7.4 s.
- **Round 1's slow repositories:** none appears in round 2, because the sample leaves out every round-1 repository.
  - As a supplementary check that has no part in the verdict, round 1's five slowest PRs were rerun with the new analyzer. The times below are for the check only, with checkout excluded:

| PR | round 1 | round 2 analyzer | cycles | incomplete |
|---|---|---|---|---|
| openclaw/openclaw#218672 | 112.3 s | 8.8 s | 0 | no |
| openclaw/openclaw#218616 | 110.8 s | 6.4 s | 0 | no |
| openclaw/openclaw#218626 | 109.3 s | 5.4 s | 0 | yes (300 files) |
| openclaw/openclaw#218665 | 104.1 s | 5.3 s | 0 | yes (300 files) |
| python/cpython#163346 | 32.7 s | 4.8 s | 0 | no |

- **Round 1's one (f) disagreement, supplementary:** odysseus-dev/odysseus `static/js/ui.js` now reports the `ui.js ↔ theme.js` cycle through the `?v=` specifiers.

## Limits

- **Who reviewed:** I wrote the reviews, and I am the same kind of reader that wrote the check. Every review row cites files and line numbers, so a person can check it.
- **New cycles missed:** C3 again produced only one cycle, so this round does not measure how many new cycles the check misses on real PRs. C1 is the recall evidence.
- **The 25 s budget:** it was never reached in this sample, so its `incomplete` path is not exercised here.
- **The 300-file limit:** it was reached in 28 of 300 runs (9%). Those runs report what they saw but say `incomplete`.

## Files

- **Sample:** `c3-sample-r2.csv`, `c3-paths-r2.jsonl`
- **Results:** `c-results-r2.jsonl`, `results-c-r2.json`
- **Reviews:** `c3-review-r2.csv`, `c2-review-r2.csv`
- **Not committed:** the run log `c-run-r2.log` and the sample log `c-sample-r2.log`.
