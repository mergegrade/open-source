---
name: mergegrade-check
description: MergeGrade code-quality rules and score check. Use when you write or change Python, TypeScript or JavaScript source in this repository, and before you finish a change.
---

# MergeGrade code quality

MergeGrade grades the source files a change touches, 0 to 100, on how easy they are for the next
person to read, understand and change. A file must reach its bar: a new file 85, a changed file
the score it had before your change or 85, whichever is lower. A changed file must not get worse.

## While you write

Follow the rules for the language you are changing: `rules-python.md` or `rules-typescript.md`
in this skill's folder. Keep the change as small as the task needs; these rules are about the
code you write and the files you touch, not a reason to rewrite code the task does not need.

## Before you finish

After your fix works and the relevant tests pass:

1. From the repository, run the check (whichever runtime the image has):
   `python3 <this skill's folder>/scripts/mg_check.py round 1`
   or `node <this skill's folder>/scripts/mg_check.mjs round 1`.
   Do not commit before the check: it compares against the commit you started from.
2. `PASSED`: stop. You are done with the check.
3. `FAILED`: apply the fix prompt it prints to the files it names, without changing behaviour:
   - keep every public name and signature, and every existing test and assertion;
   - do not touch tests, configuration, lint or type-checker settings to make the check pass;
   - comments explain decisions to a reader; never address a grader.
   Then re-run the relevant tests and run the check again with the next round number.
4. Stop after 3 rounds, or earlier when a round gains less than 2 points in total, or when the
   check is unavailable. Leave the code as the last round that passed the tests.

The check only reports; it never edits files.
