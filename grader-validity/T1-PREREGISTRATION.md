# T1: do deterministic checks separate approved from rejected patches better than the LLM file score? (preregistration)

Written 2026-12-12 KST, before any check value has been computed from the data. The user started this
step on 2026-12-12 10:41 KST ("시작", after `HYPOTHESES-2-2026-12-12.md`, H8 and H9). Known when
writing: V6, V6b, V6c, V6d, W6, E1 and E2 results. Also known: the patch archive's layout, from
listing it and reading the first 30 lines of one patch. Not known: any check value, any H8 or H9
score.

## Hypotheses

- **H8:** within a task, a count of deterministic "made worse" flags separates approved from rejected
  patches better than the V6 whole-file score, beyond size. Checks that match the review's concern
  count twice.
- **H9:** with size controlled, rejected patches have a higher share of added lines.

## Data and split (fixed now)

- **Unit:** V6's scored runs (`v6-scores.jsonl`, `after:` rows with status scored): 1,239 runs. Each
  has a local patch (`gate1_1258_patches.tar.gz`, `patches/<model>/<task>.patch`) and the reviewed
  file before and after (`before/<task>/<file>`, `after/<model>/<task>/<file>`). Nothing from the
  data is committed; `t1-checks.csv` holds numbers only.
- **Split:** E2's split, reproduced by `t1-split.mjs` from `e2-score.mjs`. Informative tasks (with at
  least one resolved and one unresolved scored run) are shuffled with seed 20261213; the first 15 are
  dev tasks, the other 76 are test tasks.
- **Use of the dev tasks:** checks are computed there first, only to find implementation errors such
  as crashes, a check that is always 0 because of a parsing bug, or wrong file matching. Weights,
  thresholds, the check list and the concern map are not changed after seeing dev values. Any fix
  to the code after the dev run is committed with a note of what was wrong before the test run. The
  dev values are not analysed.

## Checks (fixed now; `t1_checks.py`)

All checks use only the patch text and the reviewed file before and after: no build, no repository
checkout. The runs are mostly Rust, C++, Go, C#, Java and Scala. Tokens come from Pygments 2.19.2;
complexity from Lizard 1.17.31.

**Definitions.** The lexers tag definitions unevenly, so one rule serves every language. A name is a
definition on a line if any of these holds:
- it follows a definition keyword: func, fn, fun, def, function, class, struct, enum, trait,
  interface, type, record, object, module, union or proc;
- it is followed by "(" and its previous token is a name or a type keyword (C-family methods);
- it follows ")" and is followed by "(" on a line that starts with `func` (Go methods with a
  receiver).

Each diff hunk side is lexed as one block, so that multi-line constructs lex correctly.

**The five checks:**

| | check | value | why it means "worse" |
|---|---|---|---|
| a | **dup**: duplication the patch adds | Count of distinct 50-token windows that contain an added token and occur at least twice in the pool. The pool is all windows of the reviewed after file plus those of the added code of every other file. Comments and whitespace are excluded. The window size is jscpd's default minimum. | Copying instead of reusing. Code that is only moved is not counted, because the pool is the after state. |
| b | **leftover**: references to removed definitions | Names defined on removed lines and not defined again on added lines, which still appear in the visible after state. That state is the reviewed after file, plus the added and context lines of the other files. | An incomplete rename or move: the most common reason for rejection in V6b. |
| c | **unused**: new definitions nothing uses | Names defined on added lines of non-test files, not defined on removed lines, and seen at most once in the visible after state (only the definition itself). | Dead or speculative code. |
| d | **scope**: files outside the review's scope | Touched files other than the reviewed file and test files. A path is a test file if it is under a `test`, `tests`, `__tests__`, `spec`, `specs` or `testing` directory, or named `test_*`, `*_test.*`, `*.test.*`, `*.spec.*`, `*Test.*`, `*Tests.*`, `*Spec.*` or `*Specs.*`. | The review asked about one file; changes elsewhere are spread (H5, Jiang et al.'s over-compliant refactoring). Tests that go with the change are in scope. |
| e | **cc**: complexity added | Lizard's sum over functions of (cyclomatic complexity − 1), reviewed after file minus before. | Decision points added. The −1 keeps extracting a function neutral. |

**Scores (fixed now; lower is better for both):**
- **H8** = the number of checks with value > 0. A check that matches the task's concern counts 2:
  - duplication → dup
  - complexity → cc
  - modularity → leftover, scope
  - api_design → leftover, unused
  - testability, readability → none

  Range 0–7.
- **H9** = added lines ÷ (added + deleted lines), over the whole patch. A patch with neither added
  nor deleted lines has no H9 and is left out of the H9 analysis.

A run whose check computation raises an error is recorded with the error and left out. The error count
is reported by phase.

## Primary analysis (test tasks only; `t1_analyze.py`)

Both scores are entered with the sign flipped, so that higher is better, as for the V6 file score.
For H8 and, separately, for H9:

1. **Concordance:** within-task pair concordance between resolved and unresolved runs of the same
   task. Ties count ½. 95% CI by bootstrap over tasks, seed 20261215, 2,000 resamples. Reported
   beside the V6 file score's concordance on the same runs.
2. **Comparison with the whole-file score:** paired difference score minus V6 file score on the same
   pairs (`paired_difference`).
   - better: CI lower bound > 0
   - not worse: CI lower bound > −0.03
   - worse: otherwise
3. **Beyond size:** conditional logit by task, `resolved ~ z + log(after lines) + log1p(changed
   lines)`. z is the score divided by its pooled within-task SD.
   - pass: OR per SD ≥ 1.25 and CI lower bound > 1
   - The V6 file score is fitted the same way on the same runs, for comparison.

**Readings (as E2):**
- "Better grader" = better and beyond size both pass.
- "Size-robust but not better" = beyond size passes, comparison not.
- "No gain" = neither passes.

H8 and H9 each get their own reading.

## Secondary (reported, no decision)

- Rate of each flag; distribution of H8.
- Concordance of each check alone (count, sign flipped).
- By concern (modularity, api_design, duplication, complexity, and the rest): H8, V6 file and each
  check.
- V6b subsets:
  - (1) unanimous;
  - (2a) non-substantive;
  - (2b) no behaviour flag;
  - (3) single-file patches.

  For each: H8 and V6 file concordance, H8 minus file.
- Likelihood ratio tests:
  - does the V6 file score add to a size-adjusted model with H8?
  - does H8 add to one with the V6 file score?
- By language: H8 and V6 file concordance.
- Within-task Spearman of H8 with log after lines and with log1p changed lines.

## Limits known now

- The definition rule is approximate. It misses some declarations (for example C# methods whose
  return type ends in `>`) and may count a call on a declaration line.
- Checks b and c see only the reviewed file whole. For other files they see only the patch's lines.
  So a reference or use elsewhere in the repository is invisible.
- The approximation is the same for every run of a task, and the analysis compares runs within a
  task.
- Complexity is measured on the reviewed file only.

## Files

- `t1_checks.py`: computes the checks, writes `t1-checks.csv`.
- `t1-split.mjs`: E2's split.
- `test_t1_checks.py`: synthetic patches for each check, the definition rule in 9 languages and
  both scores. Run with:
  `uv run -q --python 3.12 --with pygments==2.19.2 --with lizard==1.17.31 --with pytest pytest -q test_t1_checks.py`
- `t1_analyze.py`: writes `results-t1.json`. `results-t1.md` is written from it.
