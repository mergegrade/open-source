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
