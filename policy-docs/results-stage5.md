# Stage 5 results: R6 (written rules against feedback after the fact)

2026-12-15. Preregistration: `PREREGISTRATION-R6.md` (f9a86ad, before any second-turn run;
Amendment 1 a02883d, after the smoke runs and before any main run).
Numbers: `results-r6.md`, `results-r6.json` (`r6_analyze.py`, run in the cloud on the Mac's files,
data e9477f7). Internal record; nothing here is cleared for public use.

## Verdict

**R better.** In the experiment's comparison (F against R), both labellers picked the version
written with the document's rules in 19 of the 22 decided pairs, and the version that got the
product's fix prompt once in 3.

| comparison | pairs | first wins | second wins | both "same" | labellers differ | first's win share (95% interval) | verdict |
|---|---|---|---|---|---|---|---|
| F against R (the verdict) | 30 | 3 | 19 | 0 | 8 | 13.6% (0.0 to 30.4) | **R better** |
| F against S | 30 | 8 | 14 | 0 | 8 | 36.4% (18.2 to 56.5) | not shown |
| RF against R | 30 | 6 | 14 | 0 | 10 | 30.0% (10.5 to 52.4) | not shown |
| R against N (reference) | 30 | 11 | 6 | 3 | 10 | 64.7% (41.2 to 86.7) | not shown |

- F against R with one repository left out: F's share 10.5% to 17.6%. Without the pairs where a
  second turn stopped at a denied tool call: F wins 2 of 14 decided (14.3%).
- Valid versions (tests and type check): N 100%, R 100%, F 86.7%, S 96.7%, RF 100%. All 90 second
  turns kept the tests passing; the five invalid versions fail the type check (T07 F, T21 F,
  T23 F, T25 F, T25 S).
- Labellers gave the same answer on 73.3% of the F against R pairs (kappa 0.32). Claude Code picked
  R in 27 of 30, Aside in 19 of 30.

## Arms (secondary)

| arm | valid | confirmed rule violations | either labeller | score of target files (mean) | added lines (mean) | list price per version | seconds |
|---|---|---|---|---|---|---|---|
| N | 100% | 7 | 17 | 66.8 | 55 | US$0.23 | 49 |
| R | 100% | 4 | 9 | 66.9 | 53 | US$0.25 | 51 |
| F | 86.7% | 9 | 22 | 71.5 | 427 | US$0.64 | 147 |
| S | 96.7% | 6 | 18 | 67.4 | 87 | US$0.42 | 83 |
| RF | 100% | 6 | 14 | 71.7 | 464 | US$0.72 | 165 |

- The fix prompt raised the grader's own score of the target files by 4.7 points on average (F) and
  4.8 (RF); the generic instruction by 0.6 (S). The same grader wrote the prompt, as in W4.
- A fix-prompt turn changed a median of 439 lines in the target files (F) and 366 (RF); the generic
  turn 39 (S). The first runs added a median of 38 lines (without the rules) and 42 (with them).
- The fix prompt did not lower the confirmed violations of the documents' rules (N 7, F 9, RF 6
  against R 4).
- The product's pull-request rule would have written a prompt for 4 of the 30 first runs without
  the rules and 3 of 30 with them. The experiment forced a prompt on every task (`"lowest"`), so
  26 of the 30 F turns are feedback the product would not have sent.

## How to read it

1. The measure is a blind reading of two whole diffs "of the same change". The fix prompt asks for
   the target files to be improved, not for the task, so its diff is the task plus a refactor of
   code the task did not touch. Readers saw that as a worse change.
2. Post hoc, descriptive (`r6_reasons.py`, written after the readings): of the 19 pairs both
   labellers gave to R, both one-sentence reasons cite scope (focused, unrelated refactor, beyond
   the task) in 18. In the R against N pairs, where both versions are the task alone, scope comes
   up in 3 of 60 reasons.

   | comparison | labeller | picks | reasons citing scope | reasons citing a cut diff |
   |---|---|---|---|---|
   | FR | Claude Code | F 3, R 27 | 25 of 30 | 2 |
   | FR | Aside | F 11, R 19 | 20 of 30 | 3 |
   | FS | Claude Code | F 10, S 20 | 22 of 30 | 0 |
   | FS | Aside | F 14, S 15, same 1 | 14 of 30 | 1 |
   | RFR | Claude Code | R 23, RF 6, same 1 | 24 of 30 | 1 |
   | RFR | Aside | R 14, RF 16 | 15 of 30 | 1 |
   | RN | Claude Code | N 11, R 16, same 3 | 2 of 30 | 0 |
   | RN | Aside | N 8, R 14, same 8 | 1 of 30 | 0 |

   | F's second turn, changed lines | F | R | labellers differ |
   |---|---|---|---|
   | 50 to 151 | 2 | 6 | 2 |
   | 166 to 808 | 0 | 5 | 5 |
   | 962 to 4957 | 1 | 8 | 1 |

3. So the result supports "a fix prompt applied to a small task change makes the change larger and
   off task, and blind readers prefer the focused change". It does not show that the files the fix
   prompt rewrote are harder to maintain as files: the readers were not asked that, and several
   Aside reasons that pick F say the refactored code reads better.
4. The reading is cut at 30,000 characters per version. Reasons mention a cut diff in 5 of the 60
   F against R readings (for example "its shown diff doesn't include the actual fix"); the two
   largest F turns (T18, T27) and T25 are among them.
5. The generic instruction (S) made small edits and was picked over the fix prompt more often than
   not (14 against 8), without reaching the bar.
6. R against N, read with this measure, leans to the rules (11 against 6) without reaching the
   bar, in line with R5 (4 against 7 confirmed violations, no verdict).

## What happened before and during the runs

- Smoke (before any main run): an F turn tried to rewrite a file with a `python3` script, was
  denied by the command allowance and ended asking for approval. Amendment 1 added one footer line
  saying the run is unattended, and the columns `denied_calls` and `ended_blocked`; the allowance
  did not change and blocked turns are not re-run. The first smoke data is kept apart
  (`~/r5-data/r6-smoke-before-amendment1`).
- 26 second turns ended at a denied call (F 10, S 9, RF 7). In all 26 the target files had been
  changed; most were a final check command outside the allowance, not abandoned work.
- The Mac's free disk fell during the runs (swap growth). The disk guard went from 10 to 6 to 4 GB
  (cad8f4b, 1d75841) and the run was restarted twice at the next row; after run 80 the owner
  approved clearing package caches and old scratch copies. No run was repeated: all 90 are first
  attempts with status ok.
- Cost at list price: agent runs US$32.26 (estimate was US$20 to 25), reading US$14.17 for Claude
  Code (Aside's CLI does not report cost), engine US$0.63. Agent time 2.0 hours, reading 33.6
  minutes over 422 calls (2 failed once and parsed when asked again).

## Limits

- 30 tasks in 6 repositories, one agent model, one run per arm and task.
- Both labellers are models; no human read the pairs (left out of the registration).
- F is not the product's behaviour: the product would have stayed silent on 26 of these 30
  changes. The result speaks to forcing the lowest-file prompt on every change.
- The start state of a second turn holds only the first run's code files (12 first runs had also
  edited a changelog or release notes).
