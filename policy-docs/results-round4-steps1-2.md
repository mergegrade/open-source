# Round 4, steps 1 and 2: H25 cheap check, H23 observational check, H27 ceiling

2026-12-15. Internal record; nothing here is cleared for public use.
Preregistrations: `H25-PREREGISTRATION.md` (f81f4f5), `../grader-validity/H23-PREREGISTRATION.md` (ad4ecd5).
Numbers: `results-h25.md` (readings 8231d86, made on the Mac; analysis in the cloud),
`../grader-validity/results-h23.md` (drawn, measured and analysed in the cloud).

## H25 cheap check: after better, and the reading hit its ceiling

| group | items | both pick after | both pick before | both same | differ | verdict |
|---|---|---|---|---|---|---|
| W4, fix prompt on one file (the verdict) | 60 | 56 | 0 | 0 | 4 | **after better** |
| W4, generic instruction on one file | 60 | 54 | 0 | 0 | 6 | after better |
| R6, fix-prompt turn (no rules) | 30 | 30 | 0 | 0 | 0 | after better |
| R6, fix-prompt turn (rules) | 30 | 29 | 0 | 0 | 1 | after better |
| R6, generic turn | 30 | 29 | 0 | 0 | 1 | after better |

By the preregistered rule H25 passes the cheap check: read on its own, a file the fix prompt
cleaned was picked over its start in every decided item.

What the result cannot carry:

1. **The reading does not discriminate.** Of 210 items, no item has both labellers on "before";
   Claude Code picked "before" 7 times and Aside never. The generic instruction, which changed a
   median of 36 to 39 lines and moved the score by 0.6 to 1.7 points, is picked as often as the fix
   prompt. Fix prompt minus generic: 0.0 points. The score link is empty for the same reason
   (after is picked whether or not the score rose).
2. **One model family wrote, graded and read.** The changes were made by claude-sonnet-5-5, the
   grader that wrote the fix prompt is an LLM, and both labellers run Claude models. The reasons
   name what the rubric and the prompts ask for (small named helpers, injected dependencies, doc
   comments). This shows that these readers prefer these cleanups; it is not an independent
   judgement that the code is easier to maintain.
3. The opposite-side design worked as a check of position: both labellers followed the real
   direction whichever side or direction they were shown (Claude Code: 114 of 120 files, 88 of 90
   changes).
4. 9 change items were cut at the length cap (all large R6 turns); leaving them out changes nothing.

Together with R6: the same readers picked the focused change over the change with a fix-prompt
turn (19 against 3), and pick the fix-prompt turn's code over its start when it is shown alone
(30 of 30). That is what "keep cleanups out of task changes" predicts, with the caveat of point 2.

Consequence: the separate cleanup arm stays in the sequence experiment. Its outcome there must not
be this kind of reading alone; later-task outcomes (H26) and a reader outside this model family are
needed. Two cheap checks of the reader would say how much weight this result bears: a negative
control (versions made worse by rule: do the labellers ever pick "before"?) and a labeller from
another model family on a sample.

Cost: 420 calls, 0 failed, 21.5 minutes, Claude Code list price US$11.83 (Aside's not reported).

## H23 observational check: follows the neighbours, weakly

- 608 new JS/TS source files drawn from 17 repositories; 478 units in 15 repositories entered
  (23 new files had no function, 13 did not parse, the rest lacked three measured neighbours or
  placebo files).
- Mean cognitive complexity per function, within repository: standardised coefficient of the
  directory neighbours' median +0.20 (95% interval +0.10 to +0.29); of files from other directories
  −0.01; difference +0.21 (+0.10 to +0.33). Verdict by the preregistered rule:
  **follows the neighbours**.
- Highest complexity of a function: +0.13 (+0.03 to +0.23), difference +0.11 (−0.02 to +0.28):
  not shown. Commits with an agent trailer (93 units): +0.22 (−0.01 to +0.68), descriptive.
- Reading: the association is local to the directory and small. If all of it were imitation, one
  standard deviation of cleaner neighbours would move a new file by a fifth of one; shared authors
  and shared problem difficulty take part of even that. H23 stays in the sequence experiment as an
  arm, with a modest expectation.

## H27 ceiling: set aside

All three preregistered conditions hold on numbers already in this branch: 200 of 1,057 confirmed
rules are machine-checkable (18.9%, under 25%); after writing a rule the median repository adds
0.20 lines per 1,000 that match it (under 1); without the rules agents broke 7 confirmed rules in
30 changes (0.23 per change, under 0.5). A check has little to remove on ordinary small changes.
H27 can come back for tasks chosen because rules bite.
