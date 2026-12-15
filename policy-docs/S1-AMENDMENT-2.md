# S1 Amendment 2: Archon runs on the bun release its trees ask for

Written 2026-12-15, after 9 of Archon's candidates were checked (`s1-task-checks.csv` at 1b92477:
2 passed, 5 "tests fail on the commit's tree", 2 "base run over 5 minutes"), before any agent run,
any smoke run and any engine call. Approved by the project owner on 2026-12-15 13:30 KST (decision
card, option "a separate bun 1.4.5").

## Why

The Mac mini has bun 1.2.17. Archon's 90 candidate commits ask for a newer one in `package.json`
`engines.bun` (counted in the cloud's clone): `1.4.2` in 41, `1.4.5` in 27, `^1.3.0` in 18 and
`1.4.0` in 4. At least one of the five failed checks is the old release and not the commit
(S1-005: the test runner has no `test.skipIf(...).each`). A check that fails for the machine's
tooling says nothing about the candidate, and leaving it would pick Archon's tasks by which
commits happen to run on an old bun.

## What changes

1. **One separate bun 1.4.5 for Archon.** It is installed inside the experiment's folder
   (`~/r5-data/tools/bun-1.4.5/`), from bun's own release archive for the Mac's architecture, with
   the archive's checksum compared with the release's published `SHASUMS256.txt`. The system's
   bun 1.2.17, its configuration and every other program stay as they are; nothing is added to a
   shell profile.
2. **Used for everything Archon does in S1**: the install, the task check, the guard and named
   tests, the type check, the cleanup session and the task session, in all three arms. The run
   script puts that folder first on `PATH` for Archon's commands and sessions only. The agent's
   allowed commands are unchanged (`bun run test`, `bun test`, `bun run type-check`).
3. **One release, not one per tree.** 1.4.5 is the newest release any candidate asks for and it
   satisfies `^1.3.0`; 45 trees pin 1.4.0 or 1.4.2 exactly and are run on 1.4.5 all the same. A
   tree whose install or tests refuse to run on 1.4.5 fails the task check with that reason; no
   further release is installed.
4. **Archon's 9 checks are redone** with this bun, in the same candidate order, and the new rows
   replace the old ones in `s1-task-checks.csv`. The 9 old rows are kept as
   `s1-task-checks-bun-1.2.17.csv`. This includes the two that passed and the two that ran over
   5 minutes: every Archon candidate is checked under the same tooling.
5. `s1-setup.json` records both releases (`bun` as found on the system, `bun_archon` as used).

## Unchanged

The candidate list and its order, the check's rules and time limits, pick and schedule, the arms,
the prompts, the measures and every verdict rule. firebase-tools, actual and folia-major do not
use bun.

## Limit this adds

Archon's developers ran each tree on the release it pins; here 45 of 90 candidate trees run on a
release one or more patch versions newer. A candidate that fails only for that reason is dropped,
which is a selection on tooling, smaller than the one this amendment removes.
