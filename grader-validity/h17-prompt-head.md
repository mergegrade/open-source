# Aside prompt: H17 step 1, could the added code have reused existing code? (h17-review-todo.csv)

Claude made this prompt with `node h17-run.mjs prompt` from `h17-review-todo.csv` (h17-preregistration.md).
Each item is one block of code a merged pull request added that also appears, token for token
(layout, comments and imports aside), in a different file that existed before the pull request and that the
pull request left in place. Paste everything below the line into Aside.

---

You are judging whether new code in a pull request duplicated code the project already had. For each block
below, open both links (the added block at the pull request's head commit, and the existing copy at the
base commit) and decide independently. Read enough around each copy to see what function, class or
module it belongs to.

**Verdicts.**
- `call`: the added block could have been replaced by calling or importing existing code: a function,
  method, class, hook, component or constant that already existed before the pull request, as it was or
  with an argument passed in, without changing what the new code does.
- `extract`: the two copies do the same job and should share code, but nothing existing could be called as
  it was; someone would first have to move the logic into a shared helper.
- `no`: not a real reuse opportunity. Typical cases: boilerplate or configuration every file of this kind
  repeats (a test setup, a route or schema declaration, a type or interface list, a framework template);
  data tables or fixtures; an example, template, migration or versioned snapshot that is meant to be a
  separate copy; code in a separate package or app that cannot import the other copy; the match is only
  a short generic sequence and the surrounding code does different work.

**Rules.**
- Judge only the listed block and its listed copy. Do not open other pull requests or look up any other
  verdicts.
- If a link does not open or the lines do not show matching code, answer `no` with the reason
  `link`.

**Answer format.** One line per block: `number verdict confidence(high/medium/low) one-sentence reason`.
For example: `7 call high parseDate in src/util/date.ts already does this; the new file could import it`.
