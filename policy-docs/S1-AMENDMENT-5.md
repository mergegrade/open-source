# S1 Amendment 5: a cleaned state is not failed by a test run that already failed before the cleanup

Written 2026-12-15, during the main runs, after 30 of 90 rows (Archon). Written before the task
run of the one row it touches exists, so no outcome of that row has been seen. Raised by the Mac
mini session.

## What happened

Amendment 1 says: before E's cleanup the named test files are run on the base, and a file that
does not pass there is left out of the footer and of the check after the cleanup. The run script
checks each named file alone before the cleanup, and all listed files in one command after it.

In U08 E (Archon) every named file passed alone, so none was left out. The one-command run of the
four listed files already failed on the base, before the cleanup (`listed_tests_ok_before = 0` in
`notes.json`; the script records the value and does not act on it). After the cleanup the same
command failed (477 pass, 12 fail), the type check passed, and the session's own run of the
package's test script, which runs files in separate batches, reported no failure. The row was
recorded `cleanup_invalid`. The likely cause is module mocks leaking between files in one bun
process; that is not proven.

So the check after the cleanup held against the cleanup a failure that was there before it. That
contradicts Amendment 1's rule. It is a gap between the amendment's wording ("passes there") and
the script (alone before, together after), and the smoke runs did not exercise it.

## What changes

1. **Where the one-command run of the listed test files already fails before the cleanup
   (`listed_tests_ok_before = 0`), the check after the cleanup runs the listed files one at a
   time**, the way they were checked before it. The cleaned state is valid when every listed file
   passes alone and the type check does not fail. Where the one-command run passes before the
   cleanup, nothing changes.
2. This holds for every row from now on, in C and in E.
3. **Finished rows:** only rows with `listed_tests_ok_before = 0` are looked at again; of the 30
   finished rows that is U08 E alone. Its kept `cleanup.patch` is applied to the base as the
   script would have left it and checked by rule 1, with no new cleanup session. If the state is
   valid, the row's status is corrected and its task run is made after the other rows, with the
   same prompt and settings as any task run. If it is not valid, the row stays `cleanup_invalid`.
4. The check after a task run is unchanged in rule; where it uses the same one-command form on
   files that failed together on the base, it is run file by file as well, and the row's notes say
   so.

## Why this is changed and U01 E is not

U01 E's cleanup crossed the registered 15-minute limit by a moment and stays `cleanup_error`: the
registered rule worked as written. Here the script did not do what the registered rule
(Amendment 1) says. Rules are not changed for a row's sake during the runs; a harness step that
contradicts a registered rule is corrected, before the outcome it affects exists.

## Reported with the results

- The analysis is run on the rows as corrected. The cost and reading results for E are also given
  without task U08, so the effect of this amendment on any verdict is visible.
- U08 E's task run is the only one made out of schedule order; `seq` shows it.
- Every row's `listed_tests_ok_before` is kept in `notes.json`; the Mac's report lists the rows
  where it is 0.
