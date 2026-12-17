# S3 stage 1: how to read the results

Numbers: `results-s3.md` and `results-s3.json`, written by `s3_analyze.py` from the committed data.
Rules: `PREREGISTRATION-S3.md`, `S3-AMENDMENT-1.md`. Internal record; any public use is the owner's
decision.

## What was run (2026-12-17)

- Sample (`99a9e64`): 2,127 agent PRs of 353 repositories screened, 985 kept; 150 repositories with
  2 merged and 2 closed-unmerged PRs each (600 PRs; dev 50 repositories, test 100).
- Dev: 200 of 200 graded. The two candidate checks were sharpened there, then frozen (`0e594da`,
  12:35 KST). The cloud checked that no test row was pushed before that commit and that the two
  scripts' hashes are the frozen ones at the end.
- Test: 396 of 400 graded; 4 `error` (1 file the engine refused as too large, 3 PRs where the
  frozen Python helper ran past its 5 minutes). They were not re-run. All 100 test repositories keep
  at least one pair (392 pairs, 390 with a PR score on both sides).
- Which commit was graded (test): nobody else had written on 193 PRs (last commit), 187 were cut at
  the first feedback, 16 fell to the first commit with a source change. 64 of 198 merged PRs had
  commits after the graded one, 26 of 198 closed ones.
- Cost: about US$5.3 of scoring (stop was US$30); the readers ran under subscriptions. About 6 hours.

## A. Verdicts on the test repositories

| signal | decided share | 95% interval | decided pairs | verdict |
|---|---|---|---|---|
| changed lines (baseline) | 60.4% | 54.2 to 66.8 | 389 | **separates** |
| changed files (baseline) | 52.4% | 45.3 to 59.9 | 349 | not shown |
| touches a test (baseline) | 50.0% | 37.3 to 61.9 | 132 | not shown |
| **PR score (primary)** | **48.7%** | 42.2 to 55.1 | 388 | **not shown** |
| gate passes | 63.4% | 53.5 to 73.4 | 164 | separates beyond size (size-matched pairs 21 of 32, 65.6%) |
| lowest change of an existing file | 56.2% | 50.3 to 62.3 | 352 | not shown |
| size warning | 58.7% | 44.7 to 72.0 | 109 | not shown |
| unfinished change (candidate) | 65.6% | 40.5 to 91.7 | 32 | no verdict (under 40 decided pairs) |
| mixed purpose (candidate) | 0 of 4 | | 4 | no verdict |

Side by side, merged against closed: median changed lines 115.5 and 145.5; median PR score 60.75
and 60.6; gate passed on 50.0% and 38.1%; size warning on 17.7% and 23.2%.

## B. The candidate checks

- Planted cases (rule U1): 28 of 29 found (1 of the 30 positives ended in `error`), 0 of 30
  complete changes flagged: **pass**.
- Reading: the test PRs gave 23 findings of unfinished change (7 of U1, 16 of U2) and 2 of mixed
  purpose, fewer than the 30 and 30 to draw, so all were read. Unfinished change: real by both
  readers in 17 of 23 (73.9%, bar 80%): **fail**. Mixed purpose: 0 of 2, **no verdict** (under 10).
- Stage B: unfinished change **fail**, mixed purpose **no verdict**.
- GoodCodeBench (descriptive, 7 tasks, 89 patches): unfinished change flagged on 2 of 42 approved
  patches and 9 of 47 unapproved ones; mixed purpose on none.

## What the preregistered table says

- "Another product signal separates beyond size and `score` does not": **no claim from the score;
  the gate is a lead to confirm on a new sample.**
- Both candidate checks: **not built** (unfinished change: A no verdict, B fail; mixed purpose: no
  verdict in either).

## Reading (mine)

1. **The PR score does not point at the PR maintainers merged.** 48.7% is a coin toss, 11.9 points
   under changed lines over the same pairs (−20.1 to −4.1), and the same without the 16 PRs whose
   first-opened commit is uncertain (48.5%). The medians of merged and closed PRs are 0.15 apart.
   A likely reason, not tested here: the PR score is a line-weighted mean of whole files, so it
   mostly describes the files a PR happened to touch, not what the PR did to them.
2. **Size separates, modestly** (60.4%). That is the size of effect available in this outcome:
   many closings have reasons no code signal sees.
3. **The gate is the one product signal that held**, also among pairs of similar size, and it is
   the signal that asks what the PR did (a new file reaches its bar, a changed file did not get
   worse). The dev repositories point the same way (76.8%; not a verdict). It is one of six
   signals beside the primary, so by the rule it is a lead, not a result: it needs a new sample
   where it is the primary signal. Its all-pairs share (55.6%) is not above that of changed lines
   (60.3%), because a flag ties in most pairs.
4. **The lowest change of an existing file** points the same way as the gate (56.2%, lower bound
   50.3) without reaching the bar.
5. **Unfinished change is rare and its two rules differ** (after the fact, not a verdict): flagged
   on 18 of 396 test PRs (12 closed, 6 merged). Rule U2 (a new export nobody uses) was judged real
   in 16 of 16 items, 13 of them on closed PRs; rule U1 (old function still used elsewhere) in 1 of
   7. The check as registered fails; U2 alone would be a new question for a new sample.
6. **Mixed purpose as defined fires on 2 of 396 PRs**, both merged, both judged not real. Not built.

## Departures and choices not fixed in advance

- The preregistration did not say whether the two groups share one random stream or which side of
  a repository is screened first. The Mac shuffled each group with its own `Random(20261217)` and
  screened merged PRs first (closed ones only when 2 merged passed), fixed in `s3_sample.py` before
  any grading.
- Aside has no switch to turn tools off; the reader ran in an empty folder under Guard, an answer
  made with a tool would have been discarded (none was), and every filled prompt was read in full
  before it was sent.
- Fewer than 30 items existed for each check, so the draw took all of them (the rule for that
  case). The U1/U2 split in point 5 is after the fact.
- The sharpening of the checks on the dev repositories is listed in the freeze commit's message.

## Limits

- In many AIDev repositories the person who merges is the person who asked the agent; "merged" is
  then acceptance of a result, not an independent review. Nothing here separates the two kinds.
- Agent PRs of TypeScript, JavaScript and Python repositories with 100 stars or more; no human PRs.
- The graded commit is a reconstruction of "as first opened".
- A signal that agrees with merging is not shown to measure maintainability by that; and one that
  does not agree may still measure something maintainers do not decide merges on.
- The readers of stage B are AI models.
