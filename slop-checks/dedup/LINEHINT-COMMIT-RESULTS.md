# Line-level hint from the commented commit: results (2026-12-18)

Preregistration: LINEHINT-COMMIT-PREREGISTRATION.md (8db1812). Harness dedup_run_c.py (f97a423), runs
runs-commit.jsonl (ccb8fe6, no diff or hint text). Mac, Claude Code CLI, Sonnet. 22 tasks x 2 conditions = 44 runs,
no harness error, no timeout, no repository skipped. Cost $3.47 list price (V $1.72, L $1.75; cap $30). The list was
never empty; it held X exactly where the cloud check said (12 of 22), so the frozen tool reproduced on the Mac.

Start-state check (Mac, measure() on the untouched commented commit): X called on added lines in 0 of 22.

## Verdict

| Tasks | V (review only) | L (review + list) | L only | V only | Verdict |
|---|---|---|---|---|---|
| All 22 | 7 (32%) | 5 (23%) | 0 | 2 (vm0#6081, agor#754) | **No verdict: 2 discordant tasks (rule: 6)** |
| 12 with X in the list | 5 | 4 | 0 | 1 (agor#754) | (reported only) |

Both used X: prefect#20029, vscode-bookmarks#837, nansen-cli#93, maestro#109, AutoGPT#12210.

## What the agents changed (diffs against the commented commit, read by the coordinator)

Reconstructed on the Mac from the stored diffs against base (cut at 20,000 characters, so 11 tasks are only partly
visible). Changed in a visible part: 14 runs.

- Replaced the copy with X: nansen V and L (a regex for the native token -> isNativeToken), maestro V and L (a raw
  invoke -> getCurrentBranch), AutoGPT V and L (a local base-URL helper deleted -> getAGPTServerBaseUrl), bookmarks V
  and L (a local getLineContent -> getLinePreview; L also used sortBookmarks and getFileUri), vm0#6081 V (five
  hand-written error responses -> createErrorResponse, +11 -42), agor V (URL parsing -> normalizeOptionalHttpUrl),
  prefect V and L (change in the cut part).
- Replaced a copy with a different existing function (not X): cosmos V (a hand-written BFS -> GraphSelector
  descendants), Aperant#1846 L (reading the credentials file -> _get_token_from_config_dir), vm0#7004 V and L (a UUID
  regex -> isUUID). These look like real reuse of other helpers, not wrong swaps; none of them replaced code with a
  function that does something else.
- No change in either condition, fully visible: vscode-objectscript, infinitechess, codap, em, vm0#6028.
- Partly visible: vltpkg, Aperant#1443, huggingface changed something in the cut part (net added lines fell); questdb,
  apm, vm0#5971, policyengine show no visible change and no net change.

## Reading

- **Starting from code that really contains the copy, a plain review instruction gets X used in 7 of 22.** Re-running
  the task from scratch gave 2 of 21 (DEDUP-RESULTS.md), mostly because the copy was never written (stage 1). So
  "review your change for re-implemented logic" works on a real share of maintainer-flagged copies.
- **The line-level list added nothing.** No task used X only with the list. In 8 of the 12 tasks where X was in the
  list (twice at rank 1: em, vm0#7004), L still did not use it. The gap here is not finding X: the agent saw it and
  left the code, or picked another helper.
- In the 2 discordant tasks the list run changed nothing at all, while the review-only run did. Two tasks cannot say
  whether a list distracts.
- Cost was the same in both conditions (about $0.08 a run).
- Limits: one run per task and condition; 22 tasks; 11 tasks partly visible; whether each X use is what the maintainer
  meant (same call site, all copies) was not checked beyond the diffs above.

## Why X was not used (session logs read on the Mac after the run, 2026-12-18; not preregistered)

The 32 runs without X, read in full (tool calls and results, not only the last answer). Classification on the Mac
only (reasons.json, outside git).

- X never appeared (not in the list, never searched or opened): 14.
- X appeared in a list or search result but was not discussed: 5.
- X was examined and declined: 13. Behaviour not identical (throws instead of returning null, returns a string where
  a boolean is needed, a side effect, different output or error handling, a different error message a test checks):
  10. X does a different job (bit length vs decimal digits): 2. Would need a new shared function, and the prompt said
  to make no other changes: 1.
- Of the 8 L runs with X in the list that did not use it, 7 examined X and declined; 1 passed over it.

Reading: without X in front of it, the agent mostly did not find X; with X shown, it mostly declined it for a
concrete behaviour difference. Some of those declines may be right (the difference is real); the maintainers asked
for X anyway, accepting a small wrapper or change. Untested: an instruction that accepts small wrappers.
