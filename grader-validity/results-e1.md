# E1 results: form-only edits leave the score alone, but splitting a file raises it by about 1.5 points

As preregistered in `E1-PREREGISTRATION.md` (commit 7a1c2e8, before any E1 score). Production engine,
`/internal/score-file` with noCache, each version once. 323 versions scored, none failed;
1.32M input tokens, about **US$0.32**, 4 minutes.

**Verdict by the preregistered rules: inconclusive.**
- The check is valid.
- Reformatting and reordering are neutral.
- Splitting raises the trimmed file's score by +1.6, which is above 0 but short of the +2 bar.
- The split's combined score also rises (+1.5), when the rules expected it to stay within ±1.

## Sample and transforms

| | N1 reformat | N2 reorder | S1 split | P1 rename |
|---|---|---|---|---|
| ok | 60 | 49 | 47 | 60 |
| skipped (fewer than 2 movable functions) | — | 11 | 11 | — |
| failed (export check) | — | — | 2 | — |

The 60 files are 48 TypeScript/JavaScript and 12 Python, all from V4 pull requests.

## Score change, variant minus original (0–100 points; bootstrap over files)

| variant | files | mean Δ | 95% CI | 90% CI | reading |
|---|---|---|---|---|---|
| P1 rename (positive control) | 60 | **−7.74** | −8.31 to −7.14 | | valid (≤ −5, upper < −2) |
| N1 reformat | 60 | −0.14 | −0.33 to +0.05 | −0.30 to +0.02 | neutral (inside ±1) |
| N2 reorder | 49 | −0.27 | −0.61 to +0.08 | −0.56 to +0.01 | neutral (inside ±1) |
| S1 trimmed original | 47 | **+1.59** | +0.61 to +2.64 | +0.75 to +2.43 | up, but mean below +2 |
| S1 new part file | 47 | +3.61 | +2.00 to +5.34 | | |
| S1 both files, line-weighted | 47 | **+1.49** | +1.04 to +1.95 | +1.12 to +1.89 | not inside ±1 |

## Secondary

- **How the size of the split relates to the rise.** The more lines S1 removed, the more the trimmed
  file's score rose: Spearman ρ = 0.43 (p = 0.003, 47 files). On average the trimmed file fell from
  267 to 179 lines.
- **Which criteria moved.**
  - S1 (1–5 scale): analysability +0.23 (CI 0.11–0.35) and unchecked_casts +0.15 rose; comments −0.09
    fell; the others were within ±0.07.
  - P1: naming −2.12, as intended, and analysability −0.25. The other criteria changed by at most
    0.1.
  - N1: every criterion within ±0.05.
- **By language.**

| language | N1 | N2 | S1 trimmed | S1 weighted | P1 |
|---|---|---|---|---|---|
| TypeScript/JavaScript | −0.19 (48) | −0.25 (41) | **+1.93** (+0.85 to +3.02, 39) | +1.61 (+1.12 to +2.09) | −7.56 |
| Python | +0.06 (12) | −0.35 (8) | −0.11 (−1.71 to +1.38, 8) | +0.89 (−0.52 to +2.32) | −8.44 |

## What this means

1. **The engine is not thrown by layout.** Reformatting and reordering leave the score within a few
   tenths of a point. Destroying names costs about 8 points, almost all of it on the naming criterion.
   So the score reacts to meaning and ignores layout.
2. **Splitting a file, with no other change, raises the score.**
   - **Size of the rise:** about 1.5 points for the code as a whole and 1.6 for the trimmed file.
     Both are clearly above zero; both are below the bar set for "H2 supported".
   - **Where it comes from:** analysability, and the new, smaller part files, which score about 3.6
     points higher than the original.
   - **What the split was:** mechanical (the bottom half of the functions), not organised by
     responsibility. A fair reading is that the engine rewards "small, short file" for itself, at a
     modest rate.
3. **The rise matters at the scale of earlier experiments** (descriptive, not preregistered). Within
   a GoodCodeBench task, runs differ by about 1.6 points on average (V6). A mechanical split is worth
   about as much. This fits the gate experiment: agents pushed toward a higher score made larger,
   more spread-out changes.
4. **The effect appears in TypeScript/JavaScript but not in Python.** The Python sample is small
   (8 split files), so this difference is not read further.

## Limits

- **Sample:** 60 files from V4's pull requests, only in the product's languages.
- **One kind of split:** the split is one mechanical rule. A split organised by responsibility might
  score differently.
- **Skipped files:** 11 files had too few movable functions for N2 and S1 (mostly files built from
  `const` arrow functions or classes). 2 splits failed the export check and were skipped, not fixed.

Files: `e1-files.csv`, `e1-transforms.csv`, `e1-scores.jsonl` (scores only), `results-e1.json`,
`e1-score.log`.
