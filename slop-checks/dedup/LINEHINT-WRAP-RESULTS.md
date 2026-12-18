# Reuse instruction that accepts small wrappers: results (2026-12-18)

Preregistration: LINEHINT-WRAP-PREREGISTRATION.md (77eae21). Runs: runs-wrap.jsonl (a231914), 22 tasks x W, W0 = 44 runs,
no harness error, no timeout, no repository skipped. Cost $5.07 list price (W $2.49, W0 $2.58; cap $15). Controls are
the earlier L and V runs (runs-commit.jsonl, ccb8fe6).

## Verdicts

| Comparison | New instruction | Old instruction | New only | Old only | Verdict |
|---|---|---|---|---|---|
| W (list) vs L (list) | 7 | 5 | 2 (vm0#7004, agor#754) | 0 | **No verdict: 2 discordant (rule: 6)** |
| W0 (no list) vs V (no list) | 9 | 7 | 2 (codap#2422, vm0#7004) | 0 | **No verdict: 2 discordant** |
| W vs W0 (reported) | 7 | 9 | 0 | 2 (codap, vm0#6081) | - |

On the 12 tasks with X in the list: W 6, L 4, W0 6, V 5. Median cost per run: V $0.065, L $0.077, W $0.105,
W0 $0.098 (W is 1.36 x L). Median added lines against base: V 156.5, L 164.5, W 192, W0 166.

## Reading of every changed W and W0 run (30 runs; diffs against the commented commit and the agents' lists of
accepted differences, sent by the Mac; five long diffs were partly summarised by the Mac)

- (a) Where X was used (16 runs), it replaced the copy the maintainer flagged in every case.
- The newly gained tasks are the ones declined before for a behaviour difference: vm0#7004 (getComposeById throws
  where the copy returned null), agor#754 (normalizeOptionalHttpUrl throws), codap#2422 (isNumericAttributeType also
  accepts "qualitative"). Each agent named that difference in its answer.
- (b) X itself changed: em#3843 W and W0 (rank logic pulled out of uncategorize into a new exported helper that both
  call, instead of calling uncategorize). Other existing functions changed: policyengine-us#6897 W (a new parameter on
  the existing reform builder), Aperant#1443 W0 (the shared ANSI regex, which another caller uses), and new shared
  helpers extracted in vm0#6028 W and W0 and vm0#6081 W0.
- (c) Wrong swaps (a function doing a different job): none seen.
- (d) Behaviour changes: every one we could see in the diffs was listed by the agent. The notable ones:
  Aperant#1846 W (the existing token reader rejects tokens without a known prefix), vm0#7004 (looser UUID match,
  different not-found message, a new circular import), Aperant#1443 W0 (the shared regex now strips more for its other
  caller), codap W0 ("qualitative" now takes the numeric branch). No unlisted behaviour change was found in the parts
  shown; the summarised long diffs were not checked line by line.
- (e) Changes beyond the flagged copy were more common: other helpers reused (cosmos, huggingface, vltpkg, Aperant),
  duplicates between routes merged (vm0#6028, vm0#6081), a status check swapped for an existing predicate (cosmos W0).
- The preregistered "more X but riskier" flag (W's wrong swaps plus unlisted changes exceeding L's by 3) is not
  raised: both are 0 in what was read.

## Summary

- Loosening the instruction moved X use up by 2 tasks in both pairs (5 to 7 with the list, 7 to 9 without), with no
  task going the other way. Too few to pass the rule; the direction fits "part of the caution came from our
  instruction".
- The tasks it moved are exactly the ones declined before for a small behaviour difference, and the agent disclosed
  the difference each time. It also did more reuse and extraction beyond the flagged copy, at about 1.3 to 1.5 x the
  cost.
- The list again added nothing: W0 (no list) 9 vs W (list) 7.
- The best condition so far, W0, reaches 9 of 22 flagged copies. Why the other 13 did not use X was not read for these
  runs (in the earlier runs, mostly: X never seen, or judged a different job).
