# T4 results, amended analysis: all usable files, compared within repositories

Produced by `t4_amend1.py` under `T4-AMENDMENT-1.md`. Internal record. The preregistered paired analysis is in `results-t4.md`.

- Usable files: 155 cleanup and 149 control in 58 repositories; by set {'dt': 159, 'v2b': 45, 'v2c': 100}.
- Pre-trend check: pass: 1.127 (0.844 to 1.516) on 238 files.
- Basis of the verdicts: all usable files.

**Verdict A (amended): not shown.**

**Verdict B (amended): reference only (not shown).**

### All usable files

Files in repositories with both groups: 139 cleanup and 134 control in 37 repositories. Usable cleanup files in all: 155.

| question | number | value (95% interval) | verdict on these files |
|---|---|---|---|
| A | size after / before, cleanup over control in the same repository | 0.967 (0.696 to 1.314) | not shown |
| A, no length covariate | the same | 0.966 (0.691 to 1.311) | |
| A, one vote per repository | the same, from repository means | 0.868 (0.614 to 1.271) | |
| B model 1 | factor on r per 5 points gained | 1.023 (0.651 to 1.444) | not shown |
| B model 2 | the same with size covariates | 1.205 (0.742 to 1.738) | |

Median r: cleanup files 0.746, control files 0.833. Secondary (reported only): rework share, cleanup minus control 0.108 (0.005 to 0.213); other source files changed together, ratio 1.006 (0.845 to 1.192); reverts in the after windows 9 (cleanup) and 6 (control).

### Set dt (reported only, 1,000 resamples)

Files in repositories with both groups: 76 cleanup and 68 control in 16 repositories. Usable cleanup files in all: 82.

| question | number | value (95% interval) | verdict on these files |
|---|---|---|---|
| A | size after / before, cleanup over control in the same repository | 0.928 (0.538 to 1.462) | no verdict |
| A, no length covariate | the same | 0.926 (0.524 to 1.463) | |
| A, one vote per repository | the same, from repository means | 0.679 (0.389 to 1.305) | |
| B model 1 | factor on r per 5 points gained | 1.459 (0.956 to 3.553) | no verdict |
| B model 2 | the same with size covariates | 2.045 (1.147 to 3.554) | |

Median r: cleanup files 0.796, control files 0.894. Secondary (reported only): rework share, cleanup minus control 0.087 (-0.104 to 0.265); other source files changed together, ratio 1.049 (0.803 to 1.367); reverts in the after windows 7 (cleanup) and 5 (control).

### Set v2b (reported only, 1,000 resamples)

Files in repositories with both groups: 20 cleanup and 19 control in 6 repositories. Usable cleanup files in all: 25.

| question | number | value (95% interval) | verdict on these files |
|---|---|---|---|
| A | size after / before, cleanup over control in the same repository | 1.103 (0.638 to 1.996) | no verdict |
| A, no length covariate | the same | 1.113 (0.655 to 1.979) | |
| A, one vote per repository | the same, from repository means | 1.032 (0.686 to 1.600) | |
| B model 1 | factor on r per 5 points gained | 0.847 (0.235 to 1.582) | no verdict |
| B model 2 | the same with size covariates | 0.686 (0.077 to 1.604) | |

Median r: cleanup files 0.755, control files 1.000. Secondary (reported only): rework share, cleanup minus control 0.135 (0.044 to 0.245); other source files changed together, ratio 0.733 (0.576 to 0.998); reverts in the after windows 1 (cleanup) and 1 (control).

### Set v2c (reported only, 1,000 resamples)

Files in repositories with both groups: 43 cleanup and 47 control in 15 repositories. Usable cleanup files in all: 48.

| question | number | value (95% interval) | verdict on these files |
|---|---|---|---|
| A | size after / before, cleanup over control in the same repository | 0.950 (0.545 to 1.572) | no verdict |
| A, no length covariate | the same | 0.970 (0.538 to 1.597) | |
| A, one vote per repository | the same, from repository means | 1.052 (0.588 to 1.797) | |
| B model 1 | factor on r per 5 points gained | 0.629 (0.304 to 1.365) | no verdict |
| B model 2 | the same with size covariates | 0.934 (0.457 to 2.244) | |

Median r: cleanup files 0.667, control files 0.780. Secondary (reported only): rework share, cleanup minus control 0.133 (0.026 to 0.249); other source files changed together, ratio 1.068 (0.758 to 1.411); reverts in the after windows 1 (cleanup) and 0 (control).

