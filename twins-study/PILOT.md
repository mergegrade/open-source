# Pilot result (2026-12-20, C0 once per task, Mac mini, Opus 5.5)

| Run | Task | Score | Checks failed | secs | tsc/test |
|---|---|---|---|---|---|
| w01 | ta | 0.75 | usesPct | 108 | pass |
| w02 | tb | 0.80 | usesAgo | 75 | pass |
| w03 | tc | 0.00 | reusesFileAtRef, noOwnContentsFetch, usesCountLines | 63 | pass |
| w04 | td | 1.00 | none | 57 | pass |
| w05 | te | 0.33 | usesPaginate, noOwnHttp | 95 | pass |

Spend 4.71 USD. By the preregistered rule td (1.00) is dropped; ta, tb, tc, te go to the main run (main.csv, `python3 make_main.py ta tb tc te`, seed 20261220, 24 runs).
w03's 0 was checked by hand: the agent wrote its own contents-API fetch and its own non-blank line counter.
