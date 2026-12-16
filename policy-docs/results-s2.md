# S2: MergeGrade's fix prompt against a plain cleanup instruction

Written by s2_analyze.py from the committed data; rules in PREREGISTRATION-S2.md.

30 tasks. Rows by arm and status: {'N ok': 30, 'C ok': 30, 'N2 ok': 6, 'C2 ok': 6, 'GT ok': 30, 'G ok': 30}. Agent cost of the new runs US$42.07 at list price.

## Day check

**ok.** 12 rows run again; cost on this day over cost on 15 December, geometric mean 1.06 over 12 rows valid on both days; validity differs in 0.

## C against G (the comparison the verdict is on)

**not shown.** 30 pairs: C 17, G 11, same 0, split 2; C's share of decided pairs 60.7% (41.4% to 78.6%); leaving one repository out 50.0% to 68.4%; the outside labeller alone 62.1%.

- Valid task runs where both ran (30 tasks): C 93.3%, G 93.3%.
- By labeller: claude {'G': 14, 'C': 16}; aside {'C': 13, 'G': 14, 'same': 3}; codex {'C': 18, 'G': 11, 'same': 1}.
- Shown first to Claude Code and the outside labeller: {'C': 15, 'G': 15}.
- Third 1 by how many more lines C's cleanup changed (53 to 243): 10 pairs, C 5, G 4, same 0, split 1.
- Third 2 by how many more lines C's cleanup changed (256 to 735): 10 pairs, C 5, G 5, same 0, split 0.
- Third 3 by how many more lines C's cleanup changed (786 to 4291): 10 pairs, C 7, G 2, same 0, split 1.

## C against GT (beside it)

**not shown.** 30 pairs: C 15, GT 15, same 0, split 0; C's share of decided pairs 50.0% (30.0% to 66.7%); leaving one repository out 50.0% to 50.0%; the outside labeller alone 50.0%.

- Valid task runs where both ran (30 tasks): C 93.3%, GT 86.7%.
- By labeller: claude {'C': 17, 'GT': 13}; aside {'GT': 13, 'C': 13, 'same': 4}; codex {'GT': 15, 'C': 15}.
- Shown first to Claude Code and the outside labeller: {'GT': 15, 'C': 15}.
- Third 1 by how many more lines C's cleanup changed (-222 to 59): 10 pairs, C 5, GT 5, same 0, split 0.
- Third 2 by how many more lines C's cleanup changed (62 to 463): 10 pairs, C 4, GT 6, same 0, split 0.
- Third 3 by how many more lines C's cleanup changed (502 to 4098): 10 pairs, C 6, GT 4, same 0, split 0.

## G against N (beside it)

**not shown.** 30 pairs: G 15, N 13, same 1, split 1; G's share of decided pairs 53.6% (34.6% to 71.4%); leaving one repository out 50.0% to 55.6%; the outside labeller alone 57.1%.

- Valid task runs where both ran (30 tasks): G 93.3%, N 90.0%.
- By labeller: claude {'N': 12, 'G': 16, 'same': 2}; aside {'G': 16, 'N': 10, 'same': 4}; codex {'N': 12, 'G': 16, 'same': 2}.
- Shown first to Claude Code and the outside labeller: {'G': 15, 'N': 15}.

## GT against N (beside it)

**GT better.** 30 pairs: GT 21, N 7, same 1, split 1; GT's share of decided pairs 75.0% (58.6% to 89.7%); leaving one repository out 72.2% to 77.8%; the outside labeller alone 60.7%.

- Valid task runs where both ran (30 tasks): GT 86.7%, N 90.0%.
- By labeller: claude {'N': 12, 'GT': 18}; aside {'N': 9, 'same': 4, 'GT': 17}; codex {'N': 11, 'same': 2, 'GT': 17}.
- Shown first to Claude Code and the outside labeller: {'GT': 15, 'N': 15}.

## The cleanups

- GT against C in changed lines, medians over 30 tasks: 227 against 398; near C's size (half or more): True.
- C: {'ok': 30}; median changed lines 398, mean score gain of the cleaned files 5.9, cleanup cost US$15.02 in all.
- G: {'ok': 30}; median changed lines 48, mean score gain of the cleaned files 0.7, cleanup cost US$6.13 in all.
- GT: {'ok': 30}; median changed lines 227, mean score gain of the cleaned files 2.0, cleanup cost US$8.91 in all.
- Exports, s1 C: 30 of 30 cleanups compared, 30 with exports at the base, all kept in 19, some removed or changed in 11; names at the base 483, same 468, removed 1, signature changed 14, not verified 0; cleanups with a file not compared 0.
- Exports, s1 E: 29 of 29 cleanups compared, 29 with exports at the base, all kept in 11, some removed or changed in 18; names at the base 828, same 777, removed 5, signature changed 46, not verified 0; cleanups with a file not compared 0.
- Exports, s2 G: 30 of 30 cleanups compared, 30 with exports at the base, all kept in 29, some removed or changed in 1; names at the base 455, same 454, removed 0, signature changed 1, not verified 0; cleanups with a file not compared 0.
- Exports, s2 GT: 30 of 30 cleanups compared, 30 with exports at the base, all kept in 28, some removed or changed in 2; names at the base 466, same 463, removed 0, signature changed 3, not verified 0; cleanups with a file not compared 0.

## The task runs

Medians over 24 tasks valid in all four arms:

- N: turns 19, cost US$0.28, changed lines 76, cost with the cleanup's own US$0.28.
- C: turns 22, cost US$0.29, changed lines 78, cost with the cleanup's own US$0.67.
- G: turns 19, cost US$0.28, changed lines 84, cost with the cleanup's own US$0.49.
- GT: turns 20, cost US$0.29, changed lines 70, cost with the cleanup's own US$0.56.
- Complexity per function of the files the task changed, end minus start, C minus N: 0.35 (-0.03 to 1.04) over 26 tasks.
- Complexity per function of the files the task changed, end minus start, G minus N: -0.02 (-0.15 to 0.08) over 25 tasks.
- Complexity per function of the files the task changed, end minus start, GT minus N: 0.25 (-0.04 to 0.77) over 25 tasks.

## Labelling

- claude (claude-sonnet-5-5): 120 calls, 0 failed, 6.0 minutes, US$6.11 reported.
- aside (claude-code/claude-opus-5-5): 120 calls, 0 failed, 8.8 minutes, US$0.00 reported.
- codex (gpt-5.6-terra (medium)): 120 calls, 0 failed, 26.8 minutes, US$0.00 reported.
