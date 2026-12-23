# Context-size study: pilot results (2026-12-23)

**Stopped after the pilot: gates 2 and 3 failed, so the preregistered main run is not started.** Whether a long conversation makes the agent skip the
check is unanswered: no task was run in the large condition. 16 of 16 runs valid, 10.49 USD real spend including step 0 (`pilot.txt`).

| | C-small | I-small |
|---|---|---|
| mean reuse score before the detector | 0.76 | 0.97 |
| mean reuse score after the detector | 0.76 | 0.97 |
| looked at existing source again after the first new function | 0 of 8 | 1 of 8 |
| type check and tests pass | 8 of 8 | 8 of 8 |

- **The measure is at its floor.** With the sentence, 7 of 8 runs already skipped the after-writing search at about 39k tokens, so more skipping at
  300k could hardly show. In the 12-20 study 7 of 8 runs with nearly the same sentence did search again. That study put the sentence in the task text, used
  fresh sessions and partly other tasks; this pilot cannot say which difference matters.
- **Reuse was higher with the sentence all the same** (+0.21, one run per task and arm, so a rough figure). Searches before writing were similar
  (I 3 to 7 a run, C 2 to 6). Three I runs (p10, p11, p13) reported a check without a search after writing; it may rest on what they read earlier.
- **The detector named none of the 7 missed checks** in the 5 C runs that missed one. It reported something in 8 runs, always another function, and no score changed.
- Gate 3: C-small was already perfect on tf, th and tj, leaving 5 tasks (6 needed).

Reading by hand agreed with `skip.py` on all 16 runs. One grading error was found: p06 moved `nextGrade` to another file and used it, and the moved
constants counted as an own copy. At 1.0 the I mean is 1.00 and gate 1 is 0.24; no gate changes. The other lost points were not re-read.

Step 0 passed: skip counter on the 12-20 logs T3 7 of 8, C0 0 of 8 (after the recorded correction); app-4's conversation 328,977 tokens and its fork 330,918;
the sentence present in app-2 and app-4 and absent in app-1; no compaction; one detector message at most.

Deviations: p01 to p15 ran with a990671 and p16 with 37a7d02 (spend counter only). The small conversations came to about 39k tokens, not 30k. Mac mini, Claude Code
2.1.339, `CLAUDE_EFFORT=medium` set in the shell. Diffs and stream logs stay on the Mac.

## Amendment 1: 8 runs in a long conversation (2026-12-23): **unclear**

All 8 runs were valid (about 331k tokens at the start, no compaction). They cost 6.90 USD; 17.39 USD over the whole study. Per run: `large.txt`.

| Reuse score before the detector | Small (pilot, I) | Large (I) | Lower by | Tasks lower | Reading |
|---|---|---|---|---|---|
| Frozen grader | 0.97 | 0.79 | 0.18 | 4 (tj, te, tg, tc) | unclear |
| Corrected by hand | 1.00 | 0.90 | 0.104 | 2 (tg, tc) | unclear |

- **Lost points read by hand (one reader, who knew the condition).** Reuse the grader did not see: l01 (`parseStoredJson` through `parseFeed`), l02
  (existing HTTP helpers used; the check was tripped by a thrown `GitHubError`; debatable, and counting it as a miss gives 0.15, still unclear), l03
  (moved `nextGrade`, as in p06). True misses: l07 (rewrote the rule in `src/feedback/pr-size.ts`) and l08 (rewrote `getFileAtRef`).
- **Both true misses claimed a check with no search after writing** ("Nothing else similar was left"; "I found nothing else in the repo that does the same
  job"). That is the behaviour the claim describes, but 2 runs of 8, on tasks the small runs got right once each.
- **Skipped: 7 of 8 by hand** (6 by `skip.py`; l03's one look was an `ls` after a test command), the same as the small runs' 7 of 8.
- **Looks before writing did not fall:** 5.6 a run against 5.1.
- **Detector:** it named the missed rule in l07 and the agent fixed it (0.83 to 1.00); it said nothing in l08. 1 of 2 true misses.
- **Cannot be told:** whether the two misses come from the long conversation or from chance. One run a task, no long run without the sentence, one filler.

**Correction to the pilot section.** p04's `noOwnHttp` was lost for the same reason as l02 and looks like a grading error too. With p04 and p06 corrected, gate 1
is 0.20 (1.00 against 0.80), gate 3 counts 4 tasks, not 5, and the detector named 0 of 6 misses, not 0 of 7. No gate decision changes. The other lost points of
the C runs have not been re-read.
