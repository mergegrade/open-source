# S1: the next change on cleaned code

Written by s1_analyze.py from the committed data; rules in PREREGISTRATION-S1.md.

30 tasks. Rows by arm and status: {'N ok': 30, 'E cleanup_error': 1, 'C ok': 30, 'E ok': 29}. Agent cost in all US$68.28 at list price.

## C against N: the files the task changes cleaned first

**Cost of the next change: not shown.** 26 valid pairs; cost with the cleanup over cost without, geometric mean 1.08 (1.01 to 1.16); leaving one repository out 1.06 to 1.11.

**The change itself, read blind: C better.** 30 pairs: C 22, N 7, same 0, split 1; C's share of decided pairs 75.9% (60.0% to 90.0%); leaving one repository out 68.4% to 84.2%; the outside labeller alone 66.7%.

- Valid task runs where both ran (30 tasks): C 93.3%, N 90.0%.
- By labeller: claude {'N': 15, 'C': 15}; aside {'C': 22, 'N': 6, 'same': 2}; codex {'C': 20, 'N': 10}.
- Cleanups: {'ok': 30}; median changed lines 398, mean score gain of the cleaned files 5.9, cleanup cost US$15.02 in all.
- Medians over 26 tasks valid on both sides (C / N): turns 22 / 20, output tokens 6966 / 6472, seconds 52 / 54, failed test runs before the first pass 0.0 / 0.0, changed lines 78 / 76, cost with the cleanup's own cost US$0.67 / US$0.28.
- Complexity per function of the files the task changed, end minus start, C minus N: 0.35 (-0.03 to 1.04) over 26 tasks.

## E against N: their neighbours cleaned first

**Cost of the next change: not shown.** 25 valid pairs; cost with the cleanup over cost without, geometric mean 1.02 (0.95 to 1.08); leaving one repository out 0.99 to 1.04.

**The change itself, read blind: not shown.** 29 pairs: E 12, N 14, same 2, split 1; E's share of decided pairs 46.2% (26.9% to 66.7%); leaving one repository out 35.3% to 56.2%; the outside labeller alone 55.6%.

- Valid task runs where both ran (29 tasks): E 93.1%, N 89.7%.
- By labeller: claude {'E': 13, 'N': 15, 'same': 1}; aside {'N': 11, 'same': 6, 'E': 12}; codex {'N': 12, 'E': 15, 'same': 2}.
- Cleanups: {'cleanup_error': 1, 'ok': 29}; median changed lines 1014, mean score gain of the cleaned files 8.8, cleanup cost US$21.85 in all.
- Medians over 25 tasks valid on both sides (E / N): turns 20 / 20, output tokens 6722 / 6480, seconds 59 / 55, failed test runs before the first pass 0.0 / 0.0, changed lines 84 / 76, cost with the cleanup's own cost US$0.92 / US$0.29.
- Complexity per function of the files the task changed, end minus start, E minus N: -0.01 (-0.08 to 0.06) over 25 tasks.

## Labelling

- claude (claude-sonnet-5-5): 60 calls, 1 failed, 3.0 minutes, US$3.07 reported.
- aside (claude-code/claude-opus-5-5): 59 calls, 0 failed, 4.5 minutes, US$0.00 reported.
- codex (gpt-5.6-terra (medium)): 59 calls, 0 failed, 12.6 minutes, US$0.00 reported.
