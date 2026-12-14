# H22: do the analyzer's line findings point where reviewers ask for maintainability? — preregistration

Registered 2026-12-14 (KST) before any source file was fetched, any finding computed or any
comment line located. Plan: Doc "유지보수성을 높이는 방법: 3차 가설과 검증 계획", tab "실험 설계와
분업", W2 (the same hypothesis is H4 in `H-EXPERIMENTS-PLAN.md`). Owner: cloud thread W2. Cost:
none (the analyzer's rules run locally; no engine request, no model call).

## Hypothesis

The line-level findings MergeGrade's analyzer produces (the ones a fix prompt lists) sit near
the lines where human reviewers ask for maintainability changes, more often than findings
placed at random in the same files. If it holds, the fix prompt's line findings point at places
reviewers also care about. The LLM criteria give no line numbers and are not part of this test.

## Comments

- V4's top-level human inline comments (`reply` = 0) labelled **M** in `v4-labels-final.jsonl`
  (the labels that passed the 38/40 audit), on a JS/TS (`.ts .tsx .js .jsx .mjs .cjs`) or
  Python (`.py`) file. All such comments are used, not only V4's 745 analysed files.
- **Comment line `L`:** the last line of the comment's diff hunk is the line commented on.
  Comments whose last hunk line is a deleted line (`-`, left side) are dropped and counted.
  `L` is found by matching the hunk's new-side lines (context and `+` lines, `-` and `\` lines
  skipped) against the file: the last up to 8 of them, compared with trailing whitespace
  removed, must match the file at exactly one position; `L` is the position of the last one.
  If several positions match and the hunk header (`@@ -a,b +c,d @@`, kept in the record when
  the hunk was short enough) gives a new-side line equal to one of them, that one is used.
  Otherwise the comment is dropped and counted.
- **File version:** the file at the comment's own commit (`commit`, GitHub's
  `original_commit_id`), the version the reviewer read, fetched from
  `raw.githubusercontent.com` into a folder outside the repository. Sources are never committed.

## Findings

- The analyzer's rules and thresholds (mergegrade-analyzer `7b5ffd1`, the same versions as H20):
  - JS/TS: `rubricConfig` as is: `sonarjs/cognitive-complexity` (> 15),
    `max-lines-per-function` (> 60), `max-depth` (> 4), `@typescript-eslint/no-explicit-any`,
    `@typescript-eslint/no-unused-vars`. Line = ESLint's reported start line.
  - Python: `file_metrics.py`'s rules: complexipy > 15, function > 60 lines, nesting > 4,
    `typing.cast`, ruff 0.17.6 `F401 F841 ANN401 PGH003`. Line = the line it reports.
  - The file-level `max-lines` finding and parse errors are excluded (they carry no place). A
    file that does not parse is dropped and counted.
- **All** findings are used (the product shows the first 15 per file; that cap is a secondary
  analysis). `F` = the set of distinct finding lines of the file version.

## Statistic and null

- A comment is a **hit** if some line in `F` lies within ±3 lines of `L`.
- **Observed:** share of comments that are hits.
- **Null:** for each file version with `N` lines (text split on newlines) and `k = |F|`, place
  `k` distinct lines uniformly at random in 1..N; every comment on that file version uses the
  same draw. 1,000 draws, NumPy `default_rng(20261214)`. Files with no findings stay at zero.
- **Pass** if the observed share is above the 97.5th percentile of the 1,000 null shares, with at
  least 100 comments analysed. Below 100, no verdict. Otherwise **not shown**. The one-sided
  permutation p, (1 + #null ≥ observed) / 1,001, is reported.

## Secondary (reported, no verdict)

- Contrast: the same statistic for top-level comments labelled **O** (expected weaker).
- Only the product's first 15 findings per file (by line), as the fix prompt shows them.
- Windows ±0 and ±10; finding spans (ESLint's line to endLine) instead of start lines.
- Per rule (hits by the rule of the nearest finding); JS/TS and Python separately.
- Share of hits among comments on files with at least one finding.

## Limits stated in advance

The uniform null ignores that comments and findings both gather in function bodies and changed
code, so a pass says findings are closer to maintainability comments than chance, not that they
explain them. The comment line is a single line while a reviewer's concern can span a block.
Rules that report a function's first line (complexity, length) can sit far from the line a
reviewer picks inside that function; ±3 lines was fixed in the plan before any data was seen.

Every result is reported whatever the verdict. An unfavourable result stays in this repository
and is not published outside it.
