# T4 results: the cost of the next change, from history

Produced by `t4_analyze.py` as preregistered (`PREREGISTRATION-T4.md`). Internal record.

- Event files: 762 (381 pairs). Collection status: {'ok': 762}.
- Usable pairs by set: {'dt': 37, 'v2b': 9, 'v2c': 21}.
- Pre-trend check: not readable (56 pairs).
- Basis of the verdicts: all usable pairs.

**Verdict A: no verdict.**

**Verdict B: no verdict.**

### All usable pairs

Usable pairs: 67 in 29 repositories.

| question | number | value (95% interval) | verdict on these pairs |
|---|---|---|---|
| A | size after / before, cleanup over control | 0.984 (0.696 to 1.338) | no verdict |
| B model 1 | factor on r per 5 points gained | 1.106 (0.563 to 1.513) | no verdict |
| B model 2 | the same with size covariates | 1.149 (0.551 to 1.749) | |

Median r: cleanup files 0.750, control files 0.833.

Secondary (reported only): rework share, difference in differences 0.083 (-0.076 to 0.236); other source files changed together, ratio 0.984 (0.706 to 1.325); reverts in the after windows 5 (cleanup) and 4 (control).

