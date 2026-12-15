# S1 Amendment 4: actual's sessions can run yarn, and a cleanup's import-map entries are kept

Written 2026-12-15, after the 30 tasks were picked (523ac13: Archon, firebase-tools and actual,
10 each) and after one smoke run of the three arms on S3-011, a passed candidate that is not a
task. Before any run that counts. Both points come from that smoke run and were raised by the Mac
mini session.

## Why

**yarn.** actual's developers run `yarn test` and `yarn typecheck`. The Mac has no `yarn` and no
corepack on `PATH`; the harness calls the tree's own `.yarn/releases/*.cjs` with node, so its own
checks work, but in an agent session the allowed `yarn test`, `yarn typecheck` and `yarn
workspace` all end in "command not found". The one form that works, `node .yarn/releases/….cjs
typecheck`, was tried by no session in the smoke. Both cleanup sessions therefore ended without a
type check, although the footer says the type check must still pass. C's cleanup then failed the
harness's type check on an error the session had no practical way to see, and was
`cleanup_invalid`. Left as it is, actual's C and E arms would lose runs for a reason that is the
machine's, as with bun (Amendment 2) and the test root (Amendment 3).

**package.json.** Amendment 1 keeps only code files from a cleanup. In actual's desktop-client a
new `.ts` module imported as `#components/…` needs an entry in that package's `imports` map.
Once sessions can run the type check, a cleanup that splits a file may add that entry; putting
the whole `package.json` back would then break a cleaned state that was valid when the session
ended. The footer already allows it ("Change other files only as far as this change needs it").

## What changes

1. **A `yarn` command for actual's sessions.** A small script in `~/r5-data/tools/yarn/`, named
   `yarn`, runs the yarn release that the work tree itself ships (`node <tree>/.yarn/releases/…`)
   with the arguments it was given. The harness puts that folder first on `PATH` for
   actualbudget/actual only, for sessions and commands alike. Nothing is installed outside the
   experiment's folder, and no other repository sees it. The allowed commands and the prompts are
   unchanged, in all three arms.
2. **Of a cleanup's change to a `package.json`, the change to its top-level `imports` field is
   kept**; every other field goes back to the base's value, and the file's formatting is left as
   it was as far as the edit allows. This holds in every repository. The number of such files is
   recorded with the run (`notes.json`). All other non-code files are put back as in Amendment 1.
3. **The smoke run is repeated**, three arms, on S3-011. The first smoke's rows stay in the smoke
   folder and are not data.

## Unchanged

The 30 tasks and the schedule, the arms, the prompts, the agent's allowed commands, the measures
and every verdict rule.

## Recorded, not changed

- `failed_test_runs` stays as preregistered: a call the permission check refused counts as an
  error. `denied_calls` is in the same row, so the two can be told apart. A piped command whose
  first part fails returns success and ends the count; with yarn present this case goes away for
  actual.
- **What this says about R5 and R6.** 25 session streams of R5 and R6 contain "command not found:
  yarn": actual's sessions there could not run the type check either. Of R6's five runs that
  failed the type check, four are actual's (T21 F, T23 F, T25 S, T25 F). R6's validity figures for
  F (86.7%) and S (96.7%) are therefore partly this gap, and the fix prompt's large rewrites were
  the ones most exposed to it. R6's verdict "R better" does not rest on validity: R won the
  reading and its own validity was 100%. R5 has no run that failed the type check. Neither
  study is re-run or re-judged.
