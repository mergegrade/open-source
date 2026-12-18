# T4 reading note (2026-12-18). Internal record.

**Question.** After a cleanup, are the next changes to the same file smaller (A), and does a
larger score gain go with a larger drop (B)? Measured from the later Git history of the files
of the 381 existing cleanup and control pairs. No agent was run.

**Verdicts.**

| analysis | A: size after / before, cleanup over control | verdict A | B: factor per 5 points gained | verdict B |
|---|---|---|---|---|
| preregistered, pairs (67 usable of 120 needed) | 0.984 (0.696 to 1.338) | no verdict | 1.106 (0.563 to 1.513) | no verdict |
| Amendment 1, files within repositories (139 cleanup and 134 control in 37 repositories) | 0.967 (0.696 to 1.314) | **not shown** | 1.023 (0.651 to 1.444) on 155 cleanup files | **reference only (not shown)** |

Pre-trend check of the amended analysis: pass, 1.127 (0.844 to 1.516) on 238 files.

**What it says.** The point estimate is a 3% smaller next change after a cleanup, with an
interval from 30% smaller to 31% larger. That is neither "smaller" nor "no difference": the
measure is too noisy on this sample to tell. Both groups' next changes were smaller than their
earlier ones (median r 0.75 for cleanup files, 0.83 for control files), which is why the
comparison with control files matters. Score gain shows no relation to the drop (1.02 per 5
points; with size covariates 1.21, the wrong direction, interval across 1).

**Side numbers, no verdict attached.**

- One vote per repository: 0.868 (0.614 to 1.271). Without the length covariate: 0.966.
- Rework share (changes followed within 14 days by a fix-like change to the same file), cleanup
  minus control: +0.108 (0.005 to 0.213). After a cleanup a larger share of later changes was
  followed by a fix. It is a secondary number read by a subject-line pattern, one of several
  looked at, and its interval starts at 0.005; it is a thing to keep in mind for experiment 2B,
  not a finding.
- Other source files changed together: 1.006 (0.845 to 1.192). Reverts in the after windows: 9
  (cleanup) and 6 (control).
- By set (A): dt 0.928, v2b 1.103, v2c 0.950, all with intervals from about 0.55 to 1.5 or wider.

**Pre-declared action** (PREREGISTRATION-T4.md): "A no difference or not shown: recorded beside
S1 (1.08, not shown); this line of measurement (changed lines) stops." So: the size of the next
change is not used again as an outcome. Two measurements of "the next change is cheaper after a
cleanup" now stand as not shown: S1 by agent cost (1.08) and T4 by changed lines in real history
(0.97).

**Why it could not tell.** (1) Half the planned sample had no usable later history: two thirds
of the events are 2026 commits, and a file needs 3 changes on each side. (2) The size of a
change to a file varies several-fold from change to change, so a 10% effect needs many more
files than 270. (3) The amended comparison is within repositories, not within pairs, so the two
groups' events can sit in different periods.

**Limits.** Amended after the planned sample turned out too small (chosen by the owner without
outcomes, but weaker than the original plan). Usable files under-represent recent events.
"Cleanup" is the label of the earlier experiments (V2b, V2c, DT). Lines changed is a proxy for
cost, not cost.
