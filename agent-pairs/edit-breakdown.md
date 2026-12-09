# X1 exploratory: where the edited lines come from

Not preregistered. 480/480 trial logs read. Ratio clean/messy from the same mixed model as the main analysis (log(1+x), task random intercept). Below 1 = fewer on the better-scored side.

| Measure | Ratio clean/messy (95% CI) | Mean clean | Mean messy |
|---|---|---:|---:|
| editedLines | 0.841 (0.798–0.886) | 59.4 | 74.6 |
| pairLines | 0.860 (0.809–0.914) | 28.6 | 38.4 |
| sourceLines | 0.828 (0.778–0.882) | 30.5 | 44.9 |
| testLines | 0.926 (0.829–1.035) | 29.8 | 32.0 |
| otherLines | 0.784 (0.704–0.872) | 1.9 | 6.5 |
| pairHunks | 1.049 (1.005–1.095) | 5.0 | 4.7 |
| excessPair | 0.655 (0.561–0.764) | 5.3 | 14.9 |
| refPair | 0.954 (0.932–0.978) | 25.7 | 26.8 |

Per pair (pair-file lines): D 0.64 · E 0.38 · F 0.80 · G 0.80 · H 1.15 · I 0.87 · J 1.00 · K 1.17 · L 1.17 · M 0.99 · N 0.81 · O 0.97

By direction (pair-file lines):
- degrade: 0.733 (0.663–0.810)
- refactor: 1.010 (0.944–1.080)

Write calls that created new modules on the messy side (e.g. pair E: file-table.ts 12×, counts-line.ts 4×) show agents extracting code out of the messy file; those lines count as otherLines.

Trials using Write (whole-file) on any file: clean 40, messy 69

Definitions: pairLines = lines added+removed in the pair file summed over edit calls; pairHunks = changed blocks in those edits; testLines = edits to test files; otherLines = edits to any other file; sourceLines = pairLines + otherLines; refPair = reference patch lines in the pair file for that side; excessPair = max(0, pairLines − refPair).
