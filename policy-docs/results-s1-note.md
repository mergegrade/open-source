# S1: reading of the results

2026-12-15. Verdicts are in `results-s1.md` (written by `s1_analyze.py` under
`PREREGISTRATION-S1.md` and Amendments 1 to 5). Checks made after the fact are in
`results-s1-posthoc.md` and are not verdicts. Internal record; any public use is the owner's
decision.

## What was run

30 tasks taken from real commits (Archon, firebase-tools, actual; 10 each), each from its commit's
real parent, in three arms: N (nothing first), C (the files the task changes cleaned first, in a
session of its own, with the product's fix prompt), E (three low-scoring neighbours in the same
folder cleaned first). 90 rows: N 30 ok, C 30 ok, E 29 ok and 1 `cleanup_error` (U01, the cleanup
crossed the 15-minute limit by a moment). All 89 task runs pass the task's tests; the type check
fails in 7 (N 3, C 2, E 2). Agents US$68.28 at list price (task runs 31.41, cleanups 36.87), readings
US$3.07 priced, engine about US$0.92; 6.4 hours of runs.

## Verdicts

| question | C against N | E against N |
|---|---|---|
| Is the next change cheaper? | **not shown**: 1.08 (1.01 to 1.16), 26 pairs | **not shown**: 1.02 (0.95 to 1.08), 25 pairs |
| Is the next change better, read blind? | **C better**: C 22, N 7, split 1; 75.9% (60.0 to 90.0); leave one repository out 68.4 to 84.2%; outside labeller alone 66.7% | **not shown**: E 12, N 14, same 2, split 1; 46.2% (26.9 to 66.7) |

## Reading

1. **Cleaning the files first does not make the next change cheaper.** The task run cost 8% more
   on cleaned files (the interval excludes 1, the registered bound for "more expensive", 1.18, is
   not reached). Turns, output tokens, seconds, failed test runs and changed lines are about the
   same. With the cleanup's own cost the median task costs US$0.67 against US$0.28. This agrees
   with X1 (input tokens 1.014) and with what the preregistration expected.
2. **The change made on cleaned files was preferred in a blind reading**, by the majority of three
   labellers in 22 of 29 decided pairs, in each repository (actual 7 to 2, Archon 6 to 4,
   firebase-tools 9 to 1), and by the outside labeller alone (20 to 10). The reasons for the
   cleaned side are mostly about structure (46 of 57 name helpers, modules, reuse, duplication or
   focus): the task change reuses or extends a helper, or sits in a small module, where the
   untouched file took it inline.
3. **Cleaning neighbours changed nothing that was measured.** E's task diffs were picked as often
   as N's, cost was the same, and the complexity of the files the task changed did not differ.
   H23's observational link (new files follow their folder) did not show up as an effect of
   cleaning three neighbours on a change to existing files. Without task U08 (Amendment 5) the E
   results are the same (cost 1.02; reading E 12, N 13).

## What weakens point 2

- **The labellers do not agree in strength.** Claude Sonnet alone is 15 to 15. The result rests on
  Claude Opus (22 to 6) and the OpenAI model (20 to 10). The agent that wrote every change is
  Claude Sonnet.
- **Position.** claude and codex lean to the second version shown; codex picks the cleaned side in
  6 of 12 pairs when it stands first and 14 of 18 when second. aside, which saw the reverse order,
  picks it in either position (13 of 17, 9 of 11). The majority outcome favours the cleaned side in
  both positions (7 to 4 and 15 to 3), and the opposite order for aside was part of the design for
  this reason, but the size of the effect is less certain than 75.9% suggests.
- **What a reader can separate.** A diff made on cleaned files lands in the structure the cleanup
  made: its hunks sit in the new helpers and modules. The prompt asks to judge the change and not
  the surrounding lines, but "the change sits in a focused module" is partly the cleanup's doing.
  The reading shows that the next change, as a reviewer would see it in a pull request, reads
  better after a cleanup; it does not show that the agent wrote better code line for line.
- **The counted measure does not agree.** Cognitive complexity per function of the files the task
  changed rose slightly more in C than in N during the task (+0.35, −0.03 to 1.04).
- 30 tasks, three repositories, one agent model, tasks of 60 to 200 added lines with tests given,
  no human reading.

## Against the earlier results

- R6: the fix prompt applied **after** a small task lost the blind reading to the untouched
  change (3 to 19), because the change grew beyond the task. S1's C applies the same prompt
  **before** the task, as a change of its own: the cleanup is large (median 398 changed lines) but
  is not part of what is read, and the task change that follows is preferred. Together: the
  cleanup belongs in its own pull request, ahead of the work, and not on the work's pull request.
- H25 and its reader check: the cleaned files themselves were preferred by the outside reader.
  S1 adds that a later change to them is preferred too. Neither shows an advantage of the fix
  prompt's wording over a generic instruction; S1 has no generic-instruction arm.
- Goal (나), "raising the score improves real outcomes": cost, no; the next change as read by
  models, yes under the registered rule, with the limits above. The cleaned files' score rose by
  5.9 points on average, measured by the grader that wrote the findings.

## Departures and things to state

- Amendments 2 to 4 were tooling fixes before any run that counts (bun 1.4.5 for Archon, the test
  root of actual's desktop-client, yarn for actual's sessions, a cleanup's import-map entries).
- Amendment 5 was made during the runs, before the task run it allowed existed; only U08 E met its
  condition. Rows 1 to 33 ran on the script before it.
- U01 E's cleanup finished by its own account at 899.3 s and was recorded as over the 900 s limit;
  it stays `cleanup_error`.
- Named tests left out in E because they failed on the base: U12, U19, U27. Import-map entry kept:
  U23 E.
- Archon's sessions often tried type-check commands that were refused, in all arms (a type check
  ran in 15 of 20 cleanups and 6 of 29 task sessions there; firebase-tools 20 of 20 and 25 of 30;
  actual 20 of 20 and 13 of 30; counted by the Mac mini from commands, approximate).
- Denied calls and turns that ended blocked are alike across arms (task runs N 112 / 6, C 133 / 8,
  E 115 / 8).
- 59 pairs were read by each labeller, none clipped; one Claude answer did not parse and was asked
  again.
