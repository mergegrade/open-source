# V2b labels, batch {batch}: {total} 'refactor' file changes

You are reviewing commits from open-source projects. For each item below, read the commit subject and the diff of one file, then decide:

**Is this a change that keeps the program's behaviour and aims at clearer or simpler code?**

Be strict: answer Y only when the diff itself shows code in this file being reorganised so that it is easier to read or maintain, and nothing in it changes what the program does.

- Answer **Y** if the change is a behaviour-preserving restructuring, renaming, simplification or deduplication of the logic in this file: for example, splitting a long function, merging repeated code into one helper inside the file, replacing tangled conditionals with clearer ones, or renaming for clarity.
- Answer **N** if any of these is true:
  - it adds or removes a feature, fixes a bug, or changes output, API, errors, timing or behaviour, even in edge cases;
  - it is mainly deleting code (unused functions, types, branches or imports) without reorganising what stays;
  - it changes only types, type annotations or casts;
  - it swaps one library, API or call for an equivalent one (a migration or deprecation update), or moves logic to a different place in a framework (another hook, another phase);
  - it moves code to or from another file or shared module, or re-exports it from elsewhere;
  - it is mainly a performance change, a dependency or config bump, styling or CSS, comments or docstrings, lint suppressions, or formatting only.
- The commit subject saying "refactor" is not enough; judge the diff.
- Judge only from what you see. If the diff is cut, judge from the visible part.

Reply with a table only: `| item | Y/N | one-line reason |`, one row per item, all {total} rows. Use the item numbers as written.
