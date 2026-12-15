# S1 Amendment 1: two gaps in the cleanup step

Written 2026-12-15, after the run script was written (9e7ad8e to 326b693) and 9 of Archon's
candidates were checked, before any agent run, any smoke run and any engine call. Both points were
raised by the Mac mini session while it wrote the run script to `PREREGISTRATION-S1.md`.

## 1. What a cleanup carries into the task's start state

The preregistration keeps "every change outside test and test-support files". A cleanup could
then edit CLAUDE.md, AGENTS.md or other documents, which the task session reads: a second channel
besides the code, and not what a cleanup of files is.

Changed to R6's rule: **only changes to code files are kept** (R5's `codeChanges`, outside the
test and test-support side). Documents, agent instruction files, agent settings and `.mcp.json`
that the cleanup turn changed are put back before the cleaned state is checked and committed, and
their number is recorded with the run (`notes.json`). `cleanup_empty` means no kept change.

## 2. E's extra tests are checked before the cleanup

In E the footer lists the task's guard tests and the base test files named after the cleaned
neighbours. The task check only establishes that the guard tests pass on the base. A named test
that already fails there would make the cleanup `cleanup_invalid` through no fault of its own.

Changed: before E's cleanup the named tests are run on the base. **A named test file that does
not pass there is left out** of the footer and of the check after the cleanup, and is recorded.
The guard tests are unchanged.

## Recorded, not changed

- `tests_edited` and `cleanup_tests_edited` are numbers of files; `cleanup_files` holds the paths.
  The analysis uses none of the three.
- actual's trees ship yarn 4.17.1; the run script uses the release each tree ships.
- Claude Code's per-folder memory is on in these sessions. Whatever a session writes there is
  moved into the run's folder, so a cleanup cannot leave notes for the task session.
- `failed_test_runs` follows the preregistration's wording literally: a denied call counts as an
  error, and a successful command that only names a test path ends the count.
- Found while preparing: two R5 task checks that timed out on 2026-12-14 left test processes
  running for about 16 hours, through much of R5 and all of R6. `seconds` in those two studies may
  be somewhat high; no verdict of either uses it. S1's run script stops leftovers in its own work
  tree.
