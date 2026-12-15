# S1 Amendment 3: actual's desktop-client tests run from their own package

Written 2026-12-15, after the task checks of Archon (12 checked, 10 passed) and firebase-tools
(11 checked, 10 passed) and 11 of actual's 18, before the pick, before any agent run, any smoke
run and any engine call. Raised by the Mac mini session; the layout was confirmed in the cloud's
clone at all 18 bases.

## Why

`r5-repos.json` runs actual's tests as `npx vitest run <files>` from the repository root. The
root `vitest.config.ts` lists `packages/*/vitest.config.{ts,mts}` as its projects.
`packages/desktop-client` keeps its test settings in `vite.config.mts` and has no vitest config
file, so a root run never includes it and prints "No test files found". The package's own script
is `vitest --run` from the package folder.

All 6 of actual's failed checks (recorded as "tests fail on the commit's tree") are candidates
whose tests are in `packages/desktop-client`; the 5 that passed have none there. 10 of the 18
candidates have desktop-client tests. As with bun in Amendment 2, a check that fails because the
harness cannot reach the tests says nothing about the candidate, and leaving it would remove all
front-end work from actual's tasks.

## What changes (harness only)

1. For actualbudget/actual, **test files under `packages/desktop-client/` are run with that
   package as vitest's root**: `npx vitest run --root packages/desktop-client <files>` from the
   repository root, or, if that form does not select the files, `npx vitest run <package-relative
   files>` from the package folder. The Mac proves one form on S3-003 before using it and uses
   that one form everywhere. Test files in other packages run as before.
2. This holds wherever the harness runs tests: the task check (commit's tree, base, guard tests),
   E's named tests on the base, the check of a cleaned state, and the check after a task run. A
   candidate or run with test files on both sides passes when both commands pass; each command
   has the time limit the single command had.
3. **Rechecked**: the 6 failed candidates and every desktop-client candidate not yet checked, in
   candidate order. The new rows replace the old ones in `s1-task-checks.csv`; the 6 old rows are
   kept as `s1-task-checks-actual-root.csv`. Candidates without desktop-client tests are not
   rechecked.
4. If another package turns out to be unreachable from the root in the same way, the Mac reports
   it before the pick instead of handling it alone.

## Unchanged

The prompts. Neither the task prompt nor the cleanup footer names a test command; both list test
file paths, and that stays so in all three arms. The agent's allowed commands already cover the
package's run (`npx vitest`, the repository's yarn release, `yarn workspace`). The candidate list
and order, pick and schedule, the arms, the measures and every verdict rule are unchanged.

## Recorded

- In a desktop-client task the agent has to find the package's test command itself, as a
  developer new to the repository would; a first run from the root finds no tests. This is the
  same in N, C and E. `failed_test_runs` and the turn count may be higher on these tasks for that
  reason; both are secondary measures and are compared within a task.
- R5 and R6 used the same root command, so their actual tasks probably contain no desktop-client
  work either. Not checked; no verdict of either depends on it.
