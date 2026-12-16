# S2: reading of the results

2026-12-16. Verdicts are in `results-s2.md` (written by `s2_analyze.py` under
`PREREGISTRATION-S2.md`, commit 2f73c3d, before any run). The checks marked "after the fact" below
are not verdicts. Internal record; any public use is the owner's decision.

## What was run

S1's 30 tasks (Archon, firebase-tools, actual; 10 each) with two new arms: G (the task's files
cleaned first from one plain sentence, R6's arm S wording) and GT (cleaned first from a plain
instruction to clean up thoroughly, with no finding of MergeGrade in it). Arms N (nothing first) and
C (cleaned first with the product's fix prompt) are S1's rows of 15 December. 72 new rows, all "ok"
on the first attempt: G 30, GT 30, and the day check's N2 6 and C2 6. Agents US$43.30 at list price
with the smoke runs (the stop was US$80), Claude reading US$6.11, engine about US$0.43; 4.9 hours.

Day check: **ok**. Six tasks run again in S1's arms cost 1.06 times what they cost on 15 December
(limits 0.8 to 1.25) and no row changed validity, so S1's N and C rows stand beside the new ones.

## Verdicts

| comparison | verdict | pairs decided | share (interval) | leave one repository out | outside labeller alone |
|---|---|---|---|---|---|
| C against G (the registered question) | **not shown** | C 17, G 11, split 2 | 60.7% (41.4 to 78.6) | 50.0 to 68.4% | 62.1% |
| C against GT | **not shown** | C 15, GT 15 | 50.0% (30.0 to 66.7) | 50.0 to 50.0% | 50.0% |
| G against N | **not shown** | G 15, N 13, same 1, split 1 | 53.6% (34.6 to 71.4) | 50.0 to 55.6% | 57.1% |
| GT against N | **GT better** | GT 21, N 7, same 1, split 1 | 75.0% (58.6 to 89.7) | 72.2 to 77.8% | 60.7% |

The cleanups: C changed a median of 398 lines and raised the cleaned files' score by 5.9; GT 227
lines and 2.0; G 48 lines and 0.7. GT counts as near C's size by the registered rule (half or more).
Cleanup cost in all: C US$15.02, GT US$8.91, G US$6.13.

## Reading

1. **The product's fix prompt is not shown to beat a plain instruction.** Against the one-sentence
   instruction C leads 17 to 11, which is under the registered bar (the interval reaches 41%, and
   without one repository the share is 50%). Against the plain "clean up thoroughly" instruction
   it is 15 to 15. No advantage of the prompt's wording or of MergeGrade's findings can be claimed
   from S1 or S2.
2. **S1's effect comes back without MergeGrade.** A thorough plain cleanup first leaves the next
   change preferred 21 to 7 over no cleanup, almost the figure S1 had for C (22 to 7). The
   one-sentence cleanup, which changes about 48 lines, does not show it (15 to 13). What S1 found
   is best read as an effect of how much is restructured before the change, not of who names what
   to restructure. This is a reading across comparisons registered as "beside"; it is not a
   verdict on size.
3. **The size reading points the same way, weakly.** C against G by thirds of how many more lines
   C's cleanup changed: 5 to 4, 5 to 5, and 7 to 2 where C changed at least 786 lines more. Ten
   pairs a third is too few to conclude from.
4. **A higher score did not buy a better-read next change.** C raised the score 5.9 points against
   GT's 2.0 and was preferred in exactly half the pairs. For goal (나) this is an unfavourable
   result: at this size of difference, score gained by cleaning does not separate the outcomes
   that the readers judge.
5. **Cost and safety.** No arm makes the next change cheaper (median task cost US$0.28 to 0.29 in
   all four); with the cleanup's own cost the median task is US$0.28 (N), 0.49 (G), 0.56 (GT),
   0.67 (C). GT's task runs are valid a little less often (86.7% against 90.0 to 93.3%; four type
   check failures), inside the registered margin. The export comparison flags a removed or
   re-declared export in 11 of 30 cleanups of C, 2 of 30 of GT and 1 of 30 of G; the hand check
   of S1's flags found about a third of them to be a different spelling of the same type.

## The registered consequence

The row that applies is "C against G not shown": **make no claim for the fix prompt's wording, and
put the work into the cleanup queue and the check, not into the prompt's content.** What S2 adds
to that row: the instruction to restructure thoroughly did as well as the list of findings at 60%
of the cleanup cost, so a shorter cleanup prompt is worth a mock-up before more is invested in
finding-by-finding text.

## Checks after the fact (not verdicts)

- Position: Claude Sonnet chose the side shown second in 93 of 118 decided readings and codex in
  75 of 115. The order was balanced 15 to 15 in every comparison, so this favours no arm, but it
  makes Sonnet's vote close to noise (its counts are 16 to 14, 17 to 13, 16 to 12 and 18 to 12).
  The verdicts rest mostly on Aside and codex.
- By labeller, GT against N: Sonnet 18 to 12, Aside 17 to 9, codex 17 to 11.

## Limits

- 30 tasks, three repositories, one agent model, model readers only, no person read a pair.
- N and C ran a day earlier than G and GT; the day check covers six tasks.
- The readers see the cleanup's structure inside the diff of the next change, as in S1, so
  "better" may partly be "built on tidier helpers".
- "Not shown" is not "the same": C against G would need about three times the pairs to settle
  a true share near 60%.
- One cleanup per task and arm; the cleanup's own variation is not measured.
