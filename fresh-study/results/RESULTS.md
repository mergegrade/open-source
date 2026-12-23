# Fresh-eyes check: results

## Step 0 (2026-12-23, `claude-sonnet-5-5`, 0.08 USD)

Both misses from the long conversations were found: l07 (`measureSize`, `isTooBig`, also `areaOf`) and l08 (`getFileAtRef`). l07 is an easy case: the new
function's own name points at the existing one. Two positives show that the tool runs; they say nothing about false findings.

## Step 1, development, prompt r0 (2026-12-23, `claude-sonnet-5-6`, commit 2077d96)

**Below the bar. Neither variant reached 16 of 22.** Evaluation was not run and no evaluation task was opened.

| | Hits | Median findings kept | Cost | Per change |
|---|---|---|---|---|
| one checker | 12 of 22 | 2 | 5.07 USD | 0.23 USD |
| split, up to 6 checkers | 14 of 22 | 3 | 14.78 USD | 0.67 USD |
| best before (`line_hint`, `parts`) | 12 of 22 | | | |

Split found all 12 that one checker found, and two more (apm#426, vm0#6028). It goes on by rule 1. Total spend is 19.73 USD: the row copied from
one to split (nansen-cli#93, 0.11 USD) is paid once, and the rest of the gap to 5.07 + 14.78 is rounding.

One run per task and the better of two variants, so 14 reads high. A difference of two tasks from the earlier 12 is too small to call an improvement.

Hit / kept / dropped / cost in USD:

| Task | one | split |
|---|---|---|
| Aperant#1443 | 0 / 5 / 0 / 0.53 | 0 / 5 / 0 / 1.94 |
| Aperant#1846 | 0 / 5 / 0 / 0.38 | 0 / 5 / 0 / 1.01 |
| infinitechess#661 | 0 / 0 / 0 / 0.31 | 0 / 0 / 0 / 0.22 |
| policyengine-us#6897 | 0 / 1 / 2 / 0.27 | 0 / 5 / 0 / 0.76 |
| prefect#20029 | 1 / 2 / 0 / 0.25 | 1 / 3 / 0 / 0.88 |
| AutoGPT#12210 | 1 / 4 / 0 / 0.14 | 1 / 5 / 0 / 0.43 |
| vscode-bookmarks#837 | 1 / 3 / 0 / 0.12 | 1 / 4 / 0 / 0.54 |
| astronomer-cosmos#2467 | 0 / 5 / 0 / 0.36 | 0 / 5 / 0 / 1.23 |
| codap#2422 | 1 / 1 / 0 / 0.18 | 1 / 2 / 0 / 0.27 |
| em#3843 | 0 / 2 / 0 / 0.10 | 0 / 2 / 0 / 0.14 |
| huggingface_hub#3855 | 1 / 3 / 1 / 0.19 | 1 / 2 / 0 / 0.68 |
| vscode-objectscript#1732 | 1 / 2 / 0 / 0.24 | 1 / 1 / 0 / 0.84 |
| maestro#109 | 1 / 1 / 0 / 0.07 | 1 / 1 / 0 / 0.25 |
| apm#426 | 0 / 0 / 0 / 0.15 | 1 / 4 / 0 / 0.43 |
| nansen-cli#93 | 1 / 1 / 0 / 0.11 | copied |
| agor#754 | 1 / 1 / 0 / 0.14 | 1 / 1 / 0 / 0.13 |
| questdb#6751 | 0 / 4 / 1 / 0.53 | 0 / 5 / 0 / 1.61 |
| vltpkg#1061 | 0 / 2 / 1 / 0.18 | 0 / 2 / 1 / 0.59 |
| vm0#5971 | 1 / 3 / 0 / 0.39 | 1 / 5 / 0 / 1.08 |
| vm0#6028 | 0 / 1 / 0 / 0.15 | 1 / 2 / 0 / 0.50 |
| vm0#6081 | 1 / 2 / 0 / 0.17 | 1 / 4 / 0 / 0.81 |
| vm0#7004 | 1 / 2 / 0 / 0.10 | 1 / 2 / 0 / 0.34 |

### The eight misses of split

| Task, expected function | What happened |
|---|---|
| questdb#6751 `unexpectedToken` | the job was listed, but searched only in the changed files |
| vltpkg#1061 `getDependencies` | its file was opened, the job was never listed |
| infinitechess#661 `bitLength_bisection` | opened and rejected as measuring length in another base |
| em#3843 `uncategorize` | right file and place, but named `getNewRank` inside it |
| astronomer-cosmos#2467 `run_command` | named a function of the same name in another file, and that finding fell past the limit of 5 |
| Aperant#1846 `warning` | its file was opened; answered with `print_status`, also past the limit of 5 |
| Aperant#1443 `getActiveProfileEnv` | the added lines are only comments and logs; the duplicate was there before |
| policyengine-us#6897 `_apply_ssi_exclusions` | the review asks for a missing calculation, not about duplicated code |

The last two are not re-implementations in the added code, so a better prompt is unlikely to reach them.

### Checks and faults

- 132 checker sessions; 617 Read, 456 Grep and 128 Glob calls. No search left the worktree. Two Reads did: the checker's own overflowed tool results.
- **Fault in `parse()`:** an answer with another code block before its JSON was read as unreadable. 13 of 132 answers, and 5 checkers (1 in one, 4 in split)
  counted as failed. Re-reading those answers changes no hit in either variant; the counts of kept findings may be slightly low. Fixed after this run.
- Findings past the fifth are not recorded in the output. In astronomer-cosmos#2467 a longer list would have scored a hit by name for the wrong function.
- One checker for the whole change saw only part of two large changes (Aperant#1443, questdb#6751). Split saw all of both and still missed them.

### Closed

The prompt could be revised twice, but development stops at 22 USD and another split round costs about 15. The owner chose to stop here (2026-12-23)
rather than raise the limit. Evaluation and step 2 were not run.
