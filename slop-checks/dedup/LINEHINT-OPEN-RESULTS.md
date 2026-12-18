# Open the closest existing function and say why: results (2026-12-18)

Preregistration: LINEHINT-OPEN-PREREGISTRATION.md (7f3bf2c). Harness d8ce66d (paragraph word for word; format check on
agor#754 parsed, discarded, no wording change). Data: runs-open.jsonl, open-counts.csv, dedup_open_counts.py (6008d44).
22 runs, 0 errors, 0 timeouts, $3.19 list price (+$0.07 format check).

## Manipulation check: failed, so "instruction not followed"; X use is reported, not judged

| check | needed | result |
|---|---|---|
| answers with REUSE-CHECK lines | >= 18 of 22 | 22 of 22, pass |
| median files opened, O / S0 | >= 2x | 2.5 / 0.5 = 5x, pass |
| named paths opened before the last edit | >= 80% | 30 of 116 = 26%, **fail** |

Sensitivity (not preregistered, labelled `_sed` columns): agents mostly read files with `sed -n A,Bp`, often after `cd`,
which the preregistered definition does not count. Counting those, check 3 is 77 of 116 = 66% (still a fail) and check
2 becomes 3.0 / 2.0 = 1.5x (a fail). Under either definition at least one check fails: many named functions were never
opened, or only after editing began. 7 named paths do not exist at the commented commit; from the lines read, mostly
shortened paths (relative to an app folder, or a bare file name), not invented files.

## X use (reported only)

O 8 of 22, S0 8 of 22. Discordant 4: O only questdb#6751 (`SqlException.unexpectedToken`, one-line swap) and
vm0#6081 (`createErrorResponse`); S0 only codap#2422 and vscode-objectscript#1732. Sign test p = 0.69; fewer than 6
discordant tasks, so no verdict on that count either.

Medians O vs S0: cost $0.128 vs $0.096 (1.34x), added lines 159.5 vs 163, searches 4.0 vs 3.5, distinct search terms
6.0 vs 4.5. X's definition file opened: 3 vs 3 (with `sed`: 14 vs 12). 8 of 22 O runs changed no code.

## What the REUSE-CHECK lines say about the 14 runs without X

| | runs |
|---|---|
| X named as the candidate and declined, reason a behaviour difference | 3 (huggingface_hub#3855, vm0#5971, vm0#7004) |
| X's function named and marked used, but rank logic extracted into a new shared helper instead of calling X | 1 (em#3843) |
| another function named, in X's own file | 4 (Aperant#1443, infinitechess#661, astronomer-cosmos#2467, vm0#6028) |
| another function named, X's file not named | 6 (vltpkg, Aperant#1846, codap, vscode-objectscript, apm, PolicyEngine) |
| nothing found | 0 |

The three declines: `api_object_to_dict` would emit snake_case keys for every field where the block writes a camelCase
subset; `createSafeErrorHandler` formats messages differently and the task's tests fix the message; `getComposeById`
throws on 404 where the caller must return null. In codap the agent searched for "numeric or date" style words and
found no helper; X is `isNumericAttributeType`.

## Diff reading (14 changed runs)

- (a) X at the flagged place in all 8 X runs.
- (b) X itself not changed.
- (c) No wrong swap.
- (d) Behaviour changes found were all listed by the agents. Larger ones: vscode-bookmarks#837 now exports a bookmark
  whose file path is invalid, with empty content, where the commented commit skipped it; AutoGPT#12210 exports a helper
  from the `build` feature and imports it into `copilot` (coupling); vm0#7004 the same `lib` to `commands` import cycle
  as in S0 and S2.
- (e) questdb#6751 O left the three copied TRANSACTION-keyword blocks that S0 merged into one helper; Aperant#1443 O
  left the profile handler block that S0 replaced; em#3843 and vm0#6028 extracted shared functions as before.

## Reading

The preregistered readings apply only if the check passes; it did not, so this is descriptive. Descriptively, it sits
closest to "agents open the wrong candidate": in 10 of 14 runs without X the agent named another function (4 of them in
X's own file), X was the named candidate and declined in 3, and in no run did the agent report finding nothing. Asking
for a written check made the agents write one for every run, but the lines were often filled without opening the named
function first.
