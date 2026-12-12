# M: can a change's moved code be found, and scored as one piece so a split earns nothing? (preregistration)

Written 2026-12-12 KST, before any step below has run on E1, T2, the C3 pull requests or
GoodCodeBench. The user asked for it on 2026-12-12 ("추천 순서대로 하자": first the production
check of the import-cycle check, done; then this). Nothing here changes a score, a gate or a
comment. The results decide whether to offer the user a design for one or both of: a "moved code"
line for reviewers, and scoring moved code as one group.

## Why

- E1 (`results-e1.md`): moving the bottom half of a file's functions into a new file, with no
  other change, raised the line-weighted score by **+1.49** (CI +1.04 to +1.95). The trimmed file
  rose +1.6, the new part file scored +3.6 over the original.
- T2 (`results-t2.md`): a real cleanup (+1.34) and the mechanical split (+1.26) scored the same,
  D = +0.08 (CI −0.53 to +0.70), so H10 was inconclusive. The grader cannot tell them apart.
- The import-cycle check (C, `results-c-r2.md`, deployed) catches a split only when the two files
  import each other: 35 of E1's 47 splits. The 12 one-way splits, and the score rise itself, remain.

H14: a change that moves code from one file to another can be found from the diff alone, and if the
files the code moved between are scored as **one virtual file**, a mechanical split earns about
nothing while a real cleanup keeps its gain.

## What was known when writing

- The detector (`move-detect.mjs`) and the group file (`move-group.mjs`), with their tests
  (`move.test.mjs`, 11 tests on made-up code, including E1's own S1 transform on a made-up module).
- Development checks on MergeGrade's own code only (no sampled file):
  - E1's S1 applied to 16 files of mergegrade-app `src/feedback/`: 12 of the 14 that split were
    flagged once `WINDOW` was lowered from 40 to 30 tokens and `MIN_MOVED` from 100 to 60. The two
    missed moved under 60 tokens (14 and 38). These files are smaller than E1's (E1 keeps files of
    120–450 non-blank lines with at least 4 functions). Every group file parsed.
  - The detector on mergegrade-app's last 40 commits on `main`: 14 flagged, 4 split-outs. The ones
    read by eye were real moves (for example `render.ts` → `status-lines.ts`).
- No E1, T2, C3 or GoodCodeBench file has been through the detector or the group file.

## Definitions (fixed by the committed code)

**Tokens.** For each removed or added line: blank lines, comment-only lines (`//`, `/*`, `*`, `#`) and
import lines (`import …`, `export … from`, `export { … };`, `from … import`, `const x = require(…)`)
give no tokens. Other lines are split into identifiers, numbers, string literals and single
punctuation characters. The keyword `export` is dropped. Layout therefore does not matter.

**Move.** Diff with `git diff -U0 -M` (renames detected at git's 50% default; a renamed file is the
same file). For files A ≠ B of one change: the tokens of A's removed lines that lie in some run of
`WINDOW = 30` consecutive tokens also found among B's added tokens. A → B is a **move** when that
count is at least `MIN_MOVED = 60` tokens. Copying without removing is never a move.

**Split-out.** A move A → B where A still exists after the change, B is a new file, and at least
`SPLIT_SHARE = 0.5` of B's tokens lie in windows that came from A.

**Group file.** For a split: A's text after the change, then each B's text, joined into one file at
A's path. Imports between group members are dropped, an import identical (up to whitespace) to one
already kept is dropped, and each B's other imports move up to just after A's last import. No other
text changes.

Languages: the product's (`.ts .tsx .js .jsx .mjs .cjs .py`, no `.d.ts`, no `.min.js`). Test files
are included in detection.

## Samples and versions

- **E1** (`e1-files.csv`, data in `~/Programming/e1-data`): S1 (47 splits), N1 (60), N2 (49), P1 (60).
- **T2**: the 30 valid cleanups (`t2-cleanups.csv`).
- **New variants**, made by `node m-run.mjs variants` with E1's own transform tools, unchanged:
  - **CS:** a T2 cleanup, then E1's S1 split (a real cleanup plus a mechanical split);
  - **S1N:** E1's N1 reformat, then S1 (the split code is re-wrapped);
  - **S1P:** E1's S1, then E1's P1 rename on the part file only (the moved code's local names
    change).
  A variant the tools skip or fail is reported and not fixed.
- **Real pull requests:** the 600 merged PRs of C3 rounds 1 and 2 (`c3-sample.csv`,
  `c3-sample-r2.csv`), at their recorded head and base. A PR with more than 300 source files changed
  is `too_large` and reported.
- **GoodCodeBench** (exploratory): the 1,258 patches in `~/Programming/goodcodebench-data/patches`,
  every language. Only numbers are written (`m-gcb.csv`).

## Primary tests

**M1 detection.** Split-out found for at least **95%** of E1's S1 splits, and **0** flags on the
single-file controls (N1, N2, P1, T2 cleanup).

**M2 precision on real PRs.** Every move flagged in the 600 PRs is reviewed if there are at most 150,
otherwise 150 chosen in seeded order (`m-run.mjs review-list`, seed 20261219). Verdict "true" when
the same code was removed from A and added to B at the PR's commits (layout and import lines aside).
Pass: at least 95% true and Wilson lower bound at least 90%. With fewer than 20 reviewed: at most 1
false.

**M3 split earns nothing as a group.** Per S1 file: Δ = score(S1 group file) − score(original).
Pass: mean within **±0.5** and its 90% bootstrap CI inside **±1.0** (10,000 resamples over files,
seed 20261219). Today's line-weighted rise for the same files is +1.49.

**M4 a cleanup keeps its gain as a group.** Per CS file: Δ = score(CS group file) − score(cleanup
alone). Same bars as M3. Needs at least 20 CS files, otherwise "not tested".

**M5 H10 again.** Over T2's 30 files: D′ = score(cleanup) − score(S1 group file). Pass: 95%
bootstrap CI lower bound above 0.

The scores of the originals are E1's (production, `e1-scores.jsonl`) and of the cleanups T2's
(local engine at 7e9b032, `t2-scores.jsonl`). Both matched each other on T2's engine check.

## Decision

- **Engine check first.** The first 10 E1 originals rescored by the local engine must each be within
  ±0.1 of E1's scores. Otherwise stop and report; no group score is used.
- **Moved-code signal valid** when M1 and M2 pass.
- **Group scoring valid** when M3 and M4 pass. M5 is then reported as the H10 result.
- Whatever passes is offered to the user as a product option, with a mockup before any code. A
  failure is recorded, the code is not tuned on this sample, and any change gets an amendment and a
  fresh sample.

## Secondary (reported, nothing decided)

- Recall of split-out for S1N, S1P and CS; for S1, separately on the 35 splits labelled mutual and
  the 12 not (`c1-labels.csv`).
- Per S1 file: today's line-weighted change minus the group change; the group change minus N2's
  (reorder) change.
- Real PRs: share flagged and share with a split-out, overall and per language group, with Wilson
  intervals; statuses; time.
- Real-PR effect (`m-run.mjs real`): for at most 60 split-out groups in seeded order, the score of A
  at base, A and each B at head, and the group file. Reported: today's line-weighted change against
  A's base score, the group's change, and their difference.
- GoodCodeBench (exploratory): share of patches with a move, approval rate with and without one,
  and V6's within-task pair agreement (approved vs not, after-file score) when neither run moved
  code and when either did.

## Run order (Mac mini, one heavy process at a time, no production calls)

Engine: local `wrangler dev` on mergegrade-app `main` (57f6eff or later with no change under
`src/scoring` or the score-file route), with the local-only token, as in T2.
1. `node m-run.mjs variants ~/Programming/e1-data` → `m-variants.csv`.
2. `node m-run.mjs detect ~/Programming/e1-data` → `m-detect.csv`.
3. `node m-run.mjs prs` → `m-prs.csv`, `m-moves.csv`; then `node m-run.mjs review-list` and the review
   (`m-review.csv`: repo, pr, from, to, verdict, note), reading the code at the commits named.
4. `node m-run.mjs gcb ~/Programming/goodcodebench-data` → `m-gcb.csv`.
5. `ENGINE=<sha> INTERNAL_TOKEN=<local token> node m-run.mjs check ~/Programming/e1-data`; if the
   check passes, `… score ~/Programming/e1-data`, then `… real`.
6. `python3 m_analyze.py` → `results-m.json`; write `results-m.md`.

Cost: about 100 group files plus at most about 200 real-PR files; scoring stops before US$3 at V6's
token rate. The review is done by the agent running the steps, which also wrote the detector; that is
a stated limit.

## Data and files

Committed: this file, the scripts and tests, `m-variants.csv`, `m-detect.csv`, `m-prs.csv`,
`m-moves.csv` (repository paths, token counts), `m-review.csv`, `m-gcb.csv` (ids and numbers),
`m-scores.jsonl` (scores only) and the results. Not committed: any source file of E1, T2, the
sampled repositories or GoodCodeBench.

## Amendment 1 (2026-12-12, after `results-m.md`; the user chose "감지기 고쳐 재검증")

M1, M3, M4 and M5 passed; M2 failed (89 of 150 reviewed moves true, 59.3%). The group scoring is
not changed or rerun. This amendment changes the detector and tests M1 and M2 again, M2 on PRs
the detector has never seen. The pass marks are unchanged.

- **Known before writing:** `results-m.md` and `m-review.csv`. The 61 false moves came from 5 PRs:
  34 between built, minified bundles whose lines are 80k–900k characters long, 18 between modal
  files that each re-indented their own code and shared boilerplate, 9 of the same kind in 3 other
  PRs. After the change, only the detector's 14 unit tests (on made-up code) and MergeGrade's own
  code (the same 40 app commits and 16 files as before, results unchanged: 14 commits flagged, 12 of
  14 splits found) have been run.
- **Change** (`move-detect.mjs`):
  1. **Code a file removes and adds back is not moved.** A window of A's removed tokens that also
     appears in A's own added tokens is left out before matching (re-indenting, re-wrapping or
     reordering within A).
  2. **Generated files are left out.** A file whose path has a `dist/`, `build/`, `out/`, `vendor/`
     or `node_modules/` folder or ends in `.min.js`/`.bundle.js` (and `.mjs`/`.cjs`), or that has a
     changed line of 1,000 characters or more, takes no part in matching.
  `WINDOW`, `MIN_MOVED` and `SPLIT_SHARE` are unchanged.
- **M1 again:** `M_TAG=a1 node m-run.mjs detect ~/Programming/e1-data` → `m-detect-a1.csv`, same
  rule (split-out for at least 95% of S1, 0 flags on the controls).
- **M2 on a new sample (round 3):** `C_ROUND=r3 node c-sample.mjs <analyzer>` builds it with C's
  procedure, seed 20261220, **150 PRs per language group** (450), and every repository of rounds 1
  and 2 left out. `c3-sample-r3.csv` and `c3-paths-r3.jsonl` are committed before the detector runs
  on any of it. Then `M_TAG=a1 M_SAMPLES=c3-sample-r3.csv node m-run.mjs prs`, `review-list`, and
  the review into `m-review-a1.csv` by the same rule. Pass as before: at least 95% true and Wilson
  lower bound at least 90% (fewer than 20 reviewed: at most 1 false; none reviewed: not passed).
- **Secondary (reported, nothing decided):**
  - the rounds 1–2 PRs rerun with the amended detector (`M_TAG=a1-old node m-run.mjs prs`): how many
    of the 150 moves reviewed before it still flags, how many true ones it drops, how many new ones
    appear;
  - per-PR precision on round 3: share of flagged PRs whose reviewed moves are all true;
  - flag and split-out rates on round 3 by language group.
- **Decision:** if M1 and M2 pass, the moved-code signal is valid, and with the group scoring that
  already passed, a product design (a reviewer line and group scoring of split-outs) is shown to the
  user as a mockup before any code. If M2 fails again, record it and stop tuning the detector on
  real PRs without a new decision from the user.
- **Analysis:** `M_TAG=a1 python3 m_analyze.py` → `results-m-a1.json`; write `results-m-a1.md`.
