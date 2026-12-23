# Fresh-eyes check: preregistration of steps 0 and 1 (2026-12-23)

Question: when an agent has re-implemented an existing function, can a separate checker that sees only the change and the repository name that function?
Earlier results say this is the bottleneck: naming `path:function` got it used in 21 of 41 tasks, a general "check for duplicates" in 7
(`twins-study`, Amendment 3), while model-free detectors named it in 8 of the same 41 (Amendment 4).

Fixed before the first run. Later changes are dated amendments at the end. **Approved: steps 0 and 1, at most 40 USD at list price.** Step 2 (long
conversations, about 145 USD) is not approved; its design is in the owner's design document.

## The checker (`fresh.py`, `prompts/r0.txt`)

- A new Claude Code session (`claude -p`, model alias `sonnet`; the resolved id is recorded) in a worktree at the commit before the change. It has Read,
  Grep and Glob and nothing else. It gets the added source lines, cut into pieces of at most 15 lines with a few lines before them. It is not told the
  task, the expected function, or who wrote the change. Tests, generated folders and non-source files are left out.
- The pieces are cut by line runs and blank lines, not by function as the design document said: the tasks span several languages.
- Variants: **one** checker for the whole change; **split**, one checker per about 4 pieces, at most 6, findings merged by the checkers' own confidence.
  A change of 4 pieces or fewer is the same prompt in both, so the first result is taken over.
- A finding is dropped by script when the function is not defined in that file before the change, the checker did not open the file, no call is given, or
  the lines are not in the change. At most 5 are kept.
- A failed checker (error, 15 minutes, unreadable answer) is repeated once, then counts as finding nothing. A harness error (fetch, disk) is run again.

## Step 0: does it run

The two true misses of the context-size study in long conversations (l07 `measureSize`/`isTooBig`, l08 `getFileAtRef`) go through `fresh.py smoke` where their
diffs are kept. Reported, not used in any gate.

## Step 1

**X** is the function the maintainer named (dev) or called (eval). A hit is a kept finding with X's name, and in eval also its defining file.

| | Development | Evaluation |
|---|---|---|
| Tasks | 22 rows with status `task` in `slop-checks/dedup/commit-tasks.csv`; change = base..commented commit | the 41 tasks of twins-study Amendment 3; change = the N run's diff |
| Best so far | 12 (`line_hint`, and `parts`) | 8 (`line_hint` or `parts` arm I) |
| Bar | 16 hits | 21 hits and a median of at most 5 findings |

No repository is in both sets. X's file is not recorded for the development tasks, so a hit there is by name, as in the 12 it is compared with.

1. Development, prompt r0, both variants. The one with more hits goes on; on a tie the cheaper one.
2. If it is below 16, the prompt may be revised at most twice (r1, r2) for that variant, after reading development misses. Evaluation tasks are not looked at.
3. The best round goes on if it has at least 16 hits; otherwise **stop**. Development stops at 22 USD in any case.
4. Evaluation runs once, with prompt and variant frozen in a commit made before it. "Finds the name" if both parts of its bar hold; otherwise **stop**, and step 2 is not proposed.

Reported beside it, deciding nothing: hits before the filter and why findings were dropped, whether X's file was opened, hits among the 21 tasks where the named
finding was used, name-only hits, cost, time, reads outside the folder.

## Limits known now

- One run per task, and the best of up to four development runs is chosen, so the development figure will read high. Evaluation is the figure to quote.
- The 41 tasks have been used before by other methods, though not to write this prompt. A pass needs new tasks before anything ships.
- X is one function; other good reuse findings count only in the number of findings. Whether findings are correct is not judged here.
- The changes are public pull requests, so the model may have seen the merged version.

## Correction before any result (2026-12-23)

The first call failed because the Mac's command-line login had expired, and `fresh.py` recorded it as a task where nothing was found. When
the repeated call also fails without reaching the model (zero cost, not a timeout: login, usage limit, network), it is now a harness error: not recorded,
run again. No model call had been made. `sonnet` resolves to `claude-sonnet-5-6` here; the 12-21 runs on the 41 tasks used `claude-sonnet-5-5`.
