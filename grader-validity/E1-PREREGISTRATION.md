# E1: does changing only the form of code move the score? (preregistration)

Written 2026-12-12 KST, before any E1 score exists. The user started this step on 2026-12-12 09:40 KST
("시작"), as item E1 of the plan "유지보수성 채점기의 본질적 문제: 가설과 검증 계획" (project doc) and
`HYPOTHESES-2026-12-12.md`. It tests the hypothesis that the judge uses "small and tidy is good" as a
shortcut, so that moving code to another file raises a file's score without any change in quality
(H2 in the project doc; H3 in `HYPOTHESES-2026-12-12.md`).

Known when writing: all earlier results (V3–V6d, W6, jitter). The 60 files have been drawn and their
variants built (`e1-files.csv`, `e1-transforms.csv`, committed with this file); none has been scored.

## Sample (done before this file, by code committed with it)

`e1_prepare.py`: candidates are the V4 pull-request files in the product's languages (.ts .tsx .js
.jsx .mjs .cjs .py, not .d.ts) that V4 scored, at the commit V4 scored them at
(raw.githubusercontent.com). Shuffled with seed 20261212 and taken in order; a file is kept if it
parses, has 120–450 non-blank lines and at least 4 top-level functions (function declarations, or a
single `const f = () => …` / function expression; Python module-level `def`), until 60 are kept.
Result: 60 files (48 TypeScript/JavaScript, 12 Python) after looking at 264 candidates. Sources and
variants stay outside the repository; `e1-files.csv` holds repo, PR, path, commit, sha256, line
counts and function count.

## Transforms (mechanical, no LLM)

`e1-transform.mjs` (TypeScript 5.9.3 compiler API, Prettier 3.6.2) and `e1_transform.py` (Python 3.12
`ast`, Black 25.1.0), with tests (`e1-transform.test.mjs`, `test_e1_transform.py`).

| id | transform | expected if H2 holds | role |
|---|---|---|---|
| N1 | Prettier / Black at width 120 (80 if the file is already laid out at 120, i.e. unchanged at 120); 3+ blank lines squeezed | no change | neutral |
| N2 | seeded shuffle (seed 20261212, never the identity) of the movable top-level functions among their own positions | no change | neutral |
| S1 | the bottom half of the movable functions moved, whole, to a sibling `<stem>_part<ext>`; imported back (and re-exported if exported) so the public API stays; both files scored | trimmed original scores higher; line-weighted mean of the two files unchanged | H2 core |
| P1 | local variables and parameters inside functions renamed to `v1, v2, …` by scope (TS checker symbols; Python scope walk), not exports or attribute/property names | large drop | positive control |

Movable functions: JS/TS named, non-default function declarations with a body (hoisted; with their
overloads and JSDoc); Python module-level defs that no import-time code reads (decorators, defaults,
annotations and top-level statements included), with decorators and comments directly above. N2 and
S1 need at least 2 movable functions, else the file is skipped for them (`n2_skip`, `s1_skip`).

S1 details: the part file gets the original's import statements and imports from the original the
top-level names the moved code uses; in JS/TS a name the part needs that the original did not export
is exported from the original (counted as `added_exports`).

Every variant must reparse without syntax errors and keep the original's public names (JS/TS: the
export list, plus `added_exports` for S1; Python: the names bound at module level, which S1 rebinds
by import). A failed variant is skipped and logged, never fixed by hand. As built: N1 60 ok; N2 49 ok,
11 skipped; S1 47 ok, 11 skipped, 2 failed (export check); P1 60 ok.

## Scoring

Production engine, POST /internal/score-file with noCache, one request at a time, each version once
(the engine is deterministic: `results-jitter.md`): original, N1, N2, S1-main, S1-part, P1, about
330 requests. `e1-score.mjs` → `e1-scores.jsonl` (scores and criteria only). Stop before the running
cost passes US$3.

## Readings (fixed now)

Δ = variant score minus original score, per file (0–100 scale). Bootstrap over files, 2,000
resamples, seed 20261212; 95% percentile intervals, and 90% intervals for equivalence (TOST at ±1).

- **Validity (P1):** mean Δ ≤ −5 and 95% CI upper bound < −2. If not met, the check cannot detect
  change: the result is reported as invalid and nothing else is read.
- **Neutral invariance:** N1 and N2 each with a 90% CI of the mean Δ inside ±1 point.
- **H2 supported:** S1-main mean Δ > +2 with 95% CI lower bound > 0, and the line-weighted mean of
  S1-main and S1-part minus the original with a 90% CI inside ±1. Conclusion: moving code alone
  raises the file score.
- **H2 refuted:** S1-main 90% CI inside ±1.
- Otherwise inconclusive.

Secondary, reported whatever they show: per-criterion Δ for S1-main and P1 (and N1, N2); Spearman ρ
between lines removed and S1-main Δ; every result by language (TypeScript/JavaScript, Python).
`e1_analyze.py` → `results-e1.json`, `results-e1.md`.
