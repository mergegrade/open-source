# More searching before deciding: results (2026-12-18)

Preregistration: LINEHINT-SEARCH-PREREGISTRATION.md (2950afd). Harness: dedup_run_c.py, final permission lists 63e8971
(e64509b and 5174e0f were tightened after two security reviews; 3 runs made under the earlier lists were voided and
kept on the Mac only). Runs: runs-search.jsonl (38778fb). Per-run counts from session logs: search-counts.csv
(rebuilt in 72bdc80). 44 runs, 0 errors, 0 timeouts, $4.97 list price.

## Deviations from the preregistration

- `git grep` and shell `rg` are not allowed at all (options such as `-O<cmd>`, `--open-files-in-pager`, `--pre` and
  `--hostname-bin` run programs). Shell search is `grep` (pipes, `cd` prefix), `find` without the listed actions,
  `xargs grep/wc/head`, `cut`, `tr` and fixed forms of `sort`/`uniq`; the built-in Grep and Glob tools as before.
- `cd <dir> && git ...` is still refused by the CLI's own directory check; allow rules do not lift it.
- Redirection into a file inside the working copy runs (the CLI allows it like Write(./**) and ignores deny rules for
  it); redirection outside the working copy is refused.

## X use (22 tasks each)

| | uses X | discordant | verdict |
|---|---|---|---|
| **S2 vs S0 (primary)** | 8 vs 8 | 2 (S2 only: vm0#6081; S0 only: vscode-objectscript#1732) | no verdict (fewer than 6 discordant) |
| S0 vs W0 (secondary) | 8 vs 9 | 3 (S0 only: objectscript; W0 only: vm0#6081, vm0#7004) | no verdict (fewer than 6 discordant) |

In vm0#7004 both S0 and S2 replaced the hand-written UUID regex with the existing `isUUID` but kept the hand-written
`getById` call instead of X (`getComposeById`). In vm0#6081, S0 made no change at all.

## Search behaviour (medians per run; search-counts.csv)

| | W | W0 | S0 | S2 |
|---|---|---|---|---|
| searches (mean) | 1.0 (2.1) | 3.0 (3.7) | 3.5 (4.1) | 4.0 (4.3) |
| distinct search terms | | 5.5 | 4.5 | 6.0 |
| refused tool calls | 1.0 | 1.0 | 1.5 | 1.0 |
| files opened | | 1.0 | 0.5 | 1.0 |
| cost ($) | 0.105 | 0.098 | 0.096 | 0.115 |
| X's name in any tool output (of 22) | 15 | 17 | 16 | 17 |
| same, among runs without X | | 8 of 13 | 8 of 14 | 9 of 14 |
| X's definition file opened (of 22) | 1 | 4 | 3 | 2 |
| same, among runs without X | 0 | 1 | 1 | 1 |

S2's median searches are 1.14 x S0's (the preregistered bar for "clearly more" is 1.5 x). Refused calls in S0 and S2
(89) were almost never searches: `cd ... && git` 15, attempts to run python3 or edit with sed about 25, shell loops
and others about 10, unclassified 9.

Limits of the counts: "X's name in output" is a word match, so generic names (warning, run_command, getDependencies)
inflate it; the definition-file list has more than one candidate file for seven tasks.

## Reading of the 31 changed runs (from the Mac's diffs against the commented commit and the agents' answers)

- (a) Every run counted as using X used it at the place the maintainer flagged.
- (b) X itself was not changed in any run.
- (c) Wrong swaps: none of a function doing a different job in place of the copy. One borderline case:
  astronomer-cosmos#2467 S0 reused a telemetry helper (`_compress_telemetry_metadata`) to build an XCom payload; the
  payload decodes the same but is compressed at level 9; the agent listed both points.
- (d) Behaviour changes: all that the shown diffs reveal were listed by the agents. Two are larger than "small":
  vscode-objectscript#1732 S0 (counted as using X) replaced a 154-line class picker with the existing document picker
  and listed seven user-visible differences (no Back button, drill-down instead of a tree, all document types, ...);
  vm0#7004 S0 and S2 added an import from `lib/` into `commands/` that creates an import cycle, listed by both. Some
  diffs were cut at 80 lines, so unlisted changes in the cut parts cannot be ruled out.
- (e) Changes outside the copy, as in W0: extracting shared functions (em#3843 both, vm0#6028 both, questdb#6751 S0,
  vltpkg#1061 S2 exporting two classes) and reusing other existing helpers (Aperant#1443, cosmos GraphSelector,
  huggingface_hub `print_list_output`, AutoGPT lodash `escapeRegExp`).

## Reading fixed in advance

S2 did not search clearly more than S0 (1.14 x), so by the preregistered reading the extra instruction was not
followed well enough for this run to say anything about searching more. Refused calls did not fall in S0 (the
remaining refusals were not searches), and X use stayed about the same, which fits "refused commands were not what kept
X hidden", but only weakly because refusals hardly changed.

One pattern the counts show, not tested: in most runs without X, X's name appears somewhere in tool output (for
example as a grep hit), yet X's definition file was opened in only 1 such run per condition. Agents see a hit and do
not open it; finding is less of a gap than opening and checking.
