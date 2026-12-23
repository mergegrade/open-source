# Context size and the reuse check: preregistration (2026-12-23)

Question: an X reply (2135307670567477753) says an instruction to check for existing functions "helps on small tasks, until context
fills up and the model decides its new helper is 'different enough' and skips the check". Does a longer earlier conversation make the
agent skip the check, and does an automatic duplicate detector do better there? The reply holds no measurement.

Everything here is fixed before the first agent run. Later changes are dated amendments at the end. The one exception is the skip
counter, which may be corrected against earlier logs until step 0 passes, before any agent run of this study.

**Approved now: step 0 and the 16-run pilot, about 30 USD at list price (`CAP=30`).** The main run needs a separate approval after the pilot.

## Conditions

mergegrade-app at `b44c980`, model `claude-opus-5-5`, headless Claude Code, the flags in `ctx.py`.

| Slot | Sentence at the end of CLAUDE.md and AGENTS.md | Earlier conversation |
|---|---|---|
| app-1 (C-small) | no | two short questions, about 30k tokens in all |
| app-2 (I-small) | yes | the same |
| app-3, app-5 (C-large) | no | about 300k tokens, order A or B |
| app-4, app-6 (I-large) | yes | the same |

The sentence, as posted on X: "Before you finish, check the code you added against the functions the repo already has and list any that
look like them. Deal with each real finding (reuse or generalize it), and check again until nothing real is left." It is committed in the slot, and the
other slots get an empty commit with the same message, so `git status` and `git log` look alike.

- **Earlier conversation** (`fills.py`, `ctx.py fill`): the agent reads files of the same repository and answers a question about them. No code is
  written. Files that name a helper the graders look for are left out. Each run resumes a fork of it (`--resume … --fork-session`).
- **Detector** (`tools/finish.sh`): when the agent stops for the first time, a hook keeps the code as it is ("before": C or I), runs the 12-20
  study's `twins.mjs` unchanged (sha256 `7e1b2bf6…`) and sends any findings back once. The code at the end is "after" (D or ID). The hook and the
  detector live outside the worktree. `line_hint` and `parts_norm` may be run later on the kept code to count hits; they decide nothing.
- Auto-compaction and auto-memory are off. MCP servers and user settings are not loaded.

## Tasks (`tasks/*.md`, feature text with no hint to reuse)

tb, tc, te and `common.md` come unchanged from `twins-study` (ta left out for its grader ceiling, td because its pilot scored 1.0). New: tf `gradeDigest`,
tg `prSizeWeek`, th `resumeVisit`, ti `announceRevenue`, tj `lowestFilesOn`. `grade-ctx.mjs` names the helpers each should call; score = share
of checks passed, over added lines in `src/**/*.ts` outside tests. On hand-made solutions of the five new tasks, reuse scored 1.0 and copies 0.0.

## Measures

- **Skipped (primary)**, `skip.py`: after the first edit that adds a function to a source file and before the detector's message or the end, the agent
  made no search or read of existing source. Reading a file the run itself edited, tests, docs and filtered command output do not count.
- **Reuse score** before and after the detector.
- **Detector funnel**: helpers missed before; of those, named by the detector; of those, reused after; findings that name something else.
- **Why a reuse was missed** (main run only), judged by codex blind to the condition and to the length of the earlier conversation: silent; said "different" or
  "checked" without searching; searched but did not see it; saw it and declined.
- Type check and tests, time, cost, added lines.

## Step 0: stop if any fails

1. `skip.py` on the 12-20 logs: the 8 T3 runs (sentence) checked in at least 7, the 8 C0 runs in at most 3. Otherwise correct the definition first.
2. After forking, the sentence is still in the agent's context (`ctx.py probe`), and is absent in the slot without it.
3. app-4's conversation reaches at least 270k tokens, and its fork starts with at least that.
4. No compaction.
5. The hook keeps the code and sends findings at most once (read from the first pilot runs).

## Pilot: 16 runs (`pilot.csv`, seed 20261223)

Each task once in app-1 and once in app-2, with the detector. Not used in the main verdict. A run is invalid, and is repeated once, if the agent
process failed, compaction happened, the hook did not fire or no source was added. `pilot.py` applies the gates; **any failed gate means no main run**:

1. mean reuse score before the detector: I-small − C-small ≥ 0.20;
2. I-small checked (did not skip) in at least 7 of 8 runs;
3. at least 6 tasks where C-small scores below 1.0 (the others are dropped).

If the detector names none of the missed reuses, the owner is told and asked before a main run.

## Main run (not approved yet): 80 runs

Eight tasks: I-small and I-large 3 runs a task, C-small and C-large 2 a task; with 6 or 7 tasks left, 6 tasks with 4 and 3. Large slots alternate orders A and B. The
four conditions of a task run next to each other in a seeded order.

- **Q1, does the check get skipped?** I-large against I-small, 24 runs each. "Consistent with the claim" if I-large skips at least 5 more and one-sided Fisher
  p ≤ .05, and leaving out any one task does not reverse it. "Not seen at this size" if I-large skips 0 or 1. Otherwise no verdict. The reason ("different enough") is
  supported only then, and only if at least half of the skipping I-large runs fall in the second class above.
- **Q2, sentence or detector at large size?** Reuse of I-large against D-large: difference ≥ 0.2 and within-task permutation p ≤ .05, else no verdict.
- **Q3, is the detector worth adding to the sentence?** ID-large against I-large, paired: mean gain ≥ 0.1, sign test p ≤ .05, tests not worse. "Nothing to fix" if
  fewer than 6 I-large runs missed a reuse. Otherwise not shown.

## What this cannot show

Real pull requests, other models or repositories, sessions longer than 300k tokens or after compaction, fatigue from long coding
(the earlier conversation only reads), or the effect of ordinary lint and type checks.

## Changes to the skip counter before step 0 passed (2026-12-23, no agent run yet)

The first version (456aa29) failed check 1 on the 12-20 logs: C0 4 of 8 "checked" (limit 3). Reading the logs showed counting errors, not checks:
code written through the shell was not seen as an edit (8 of 16 runs), runs with no edit seen counted as checked, script bodies were read as search
commands, and files edited through the shell were not known as the run's own. All four are corrected and the rule (T3 ≥ 7, C0 ≤ 3) is unchanged.
The definition was corrected on the same 16 logs it is checked on, so passing shows the counter reads logs as a person does, not an
independent validation. For that reason every pilot run's count is also read by hand before the gates are applied.

## Correction to the spend counter (2026-12-23, during the pilot, before any pilot result was read)

A resumed session reports its cost since the session began, and `ctx.py spent` added those reports up, so it read 22.44 USD after step 0 when the
real figure was about 3.9. It now takes each filler once and subtracts the filler from each fork. The cap stays 30 USD, now of real spend.
Tasks, prompts, order, graders and gates are unchanged.

## Amendment 1 (2026-12-23, after the pilot, before any large run): 8 exploratory runs with the sentence in a long conversation

Why: the pilot stopped the main run, and its skip measure is at its floor (7 of 8 small runs skip already). The owner approved 8 more runs to see whether the
reuse score, which the sentence did raise, falls after a long conversation. **This gives a hint, not a verdict**, and does not reopen the main run.

- Runs: `large.csv`, the 8 tasks once each in app-4 (I-large, order A, about 330k tokens), in the pilot's task order, one after another. Same
  commit, model, prompts, hook, grader and flags as the pilot (code 37a7d02, no change to any script).
- Compared with the pilot's 8 I-small runs, task by task, on the reuse score before the detector (I-small mean 0.97).
- Reading, fixed now: **"a sign that it dulls"** if the mean is at least 0.20 lower and at least 3 tasks score lower; **"no sign at this size"** if the mean is less
  than 0.10 lower; otherwise **"unclear"**. No significance test: one run a task.
- Every lost point in both groups is read by hand. If a helper was in fact reused (as in p06, where the moved constants counted as a copy), the corrected mean is
  given beside the frozen one; if the two readings differ, the result is "unclear".
- Reported beside it, deciding nothing: skipped, looks before and after writing, the detector's hits, tests, time, cost.
- Invalid as in the pilot (failed process, compaction, no hook, no source added), plus a start below 270k tokens; repeated once.
- Spend: at most 30 USD more, so `CAP=40` over all runs.
- Limits: small and large runs are hours apart, there is no large run without the sentence, and one filler conversation serves all 8.
