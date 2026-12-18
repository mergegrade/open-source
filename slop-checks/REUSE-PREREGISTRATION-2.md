# Reuse list experiment, round 2 (preregistration, 2026-12-18)

Follows REUSE-PREREGISTRATION.md (90f1eb1), which stopped at Q1 with 11 tasks (REUSE-STEP1-STOP.md, 3d2655c).
A search of all of AIDev (reuse-source/README.md, d6ca988) found at most 24 agent PRs where a reviewer asked to
use an existing function X, the PR's final code newly calls X, and X exists at the PR's start. Approved
2026-12-18 (card "24개로 작은 실험 사전 등록"): a small experiment on these, threshold 20, about 50 runs on the Mac.

Everything not stated here is as in REUSE-PREREGISTRATION.md: hypothesis H-L, list building (index, query, 30
nearest, line format), Q2, prompts (list preamble, footer), agent and run settings, valid run, "uses X", reported
extras, and the verdict table's L better / at a cost / N better / not shown rules.

## Tasks

Source: the 26 comments on 24 PRs with a non-empty `reader_x` in reuse-source/reuse2-candidates.csv. Start commit
(base) = parent of the PR's first commit on the final head's first-parent chain; commented state = the comment's
commit (inline comments) or the last first-parent PR commit dated before the comment (thread comments), as in
reuse-source.

X is re-checked with the round-1 code (reuse_prepare.py, tree-sitter call names): X is accepted only if it is in
F for that comment (called on lines the final head added relative to base, not on lines the commented state
added, and a function of 3+ lines in a checked path at base). A PR with several accepted X (two comments) counts
as using X when its run calls any of them.

Task text, first available: the Copilot "Original prompt" block; the body (with title) of an issue the PR body
says it fixes/closes/resolves (AIDev issue table, else GitHub); else the PR title and first body paragraph with
the names of functions the PR added by the earliest commented state scrubbed to "a helper". Drop a task whose text
names any of its X. Cut at 6,000 characters.

**Q1: stop and report if fewer than 20 tasks remain.**

## Runs

Pilot: the first 2 tasks in seeded order (seed 20261224), N and L each. The pilot may change the list preamble or
footer once (amendment committed before the main run). If it does, the 2 pilot tasks are run again with the final
text and those runs count; if not, the pilot runs count as they are. Then the remaining tasks, N and L back to
back in seeded order. About 50 runs.

## Verdict changes (because the task set is small)

- No verdict if fewer than **15** valid pairs, fewer than 6 discordant pairs, or rate(N) >= 0.70 (Q3).
- Other rules as round 1 (L - N >= 0.20, one-sided exact sign test p <= 0.05 over discordant pairs, difference
  > 0 with any one repository left out, cost and added lines <= 1.3x for "L better").

With 20-24 pairs this needs a large effect: discordant 6:0, 7:1 or 9:2 for L passes, 8:2 fails.

## Known weaknesses (stated before running)

- One reader (Claude) chose which comments are real reuse requests; many thread comments are AI-written reviews
  posted from people's accounts, so "the maintainer pointed at X" is weaker than in round 1.
- The commented state of thread comments is dated, not exact.
- 16 of 24 PRs were Claude Code PRs; the agent here is also Claude Code (Sonnet), so Q3 (N already uses X) is
  more likely than in round 1.
- vm0-ai/vm0 has 4 tasks; the leave-one-repository-out rule guards against it carrying the result.

## Cost

About 50 runs, 2-4 hours on the Mac, US$25-75 at list prices on the Mac's Claude login.
