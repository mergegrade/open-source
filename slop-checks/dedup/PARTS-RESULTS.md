# Searching at part size: results (2026-12-18)

Preregistration: PARTS-PREREGISTRATION.md (69fcd5d). Frozen: 4190487. Counts: parts-main.csv, parts-dev.csv (b3571dd).
No agent runs. $2.53 list price (DEV $0.43, 22 tasks $2.10). One technical rerun: on vscode-bookmarks the part lister
returned no JSON in its first call; that call was repeated once (noted in b3571dd).

## Development (6 DEV tasks, line_hint 3)

P 4, I 2, union 4. One round; the only fix was a parser change (non-numeric ids in summary output). I's threshold was
fixed at 0.25, the lowest value tried that listed both eligible X (0.254 and 0.64). 4 of the 6 DEV X are over 15
lines or edited functions, so I could not reach them.

## Main result (22 tasks): no arm passes

| | X in list | median list size | notes |
|---|---|---|---|
| baseline line_hint | 12 | | |
| P parts (name and job) | 12 | 12 (median 16 parts) | X in some part's pool in 17; code-word leg reached X in 15, name leg in 13 |
| I helper bodies | 5 | 11.5 | X eligible as a helper in 13; eligible X scored >= 0.25 in 7, 2 cut by the cap of 40 |
| P or I | 12 | | every I hit is also a P hit |
| P or I or line_hint | 15 | | new vs line_hint: prefect, questdb, huggingface_hub; lost: infinitechess, vm0#5971, vm0#6028 |

By the preregistered rule part-size search is not shown to put X in front more often than code words, and agent runs
with these lists are not proposed. Of the 6 tasks where X's name never appeared in O's tool output, P finds 2
(astronomer-cosmos at rank 6, vscode-objectscript); vltpkg, Aperant#1846, codap and PolicyEngine are found by no arm.

Not preregistered: across every list built today (line_hint, JOBSEARCH A, B, C, P, I), X appears for 17 of 22 tasks,
but only with several lists of up to 40 candidates each. Never found: vltpkg#1061, codap#2422, Aperant#1443, vm0#6081,
policyengine-us#6897.

## Why P and I missed (from the Mac's notes; part sentences and summaries stay outside git)

- Picker rejected a near match with X in the pool (5 tasks): infinitechess (part "count the decimal digits of a big
  integer", X "computes the number of bits of a BigInt"; picker chose `bitLength` and `getEffectiveDecimalPlaces`);
  vm0#6081 (parts "convert a not-found error into a 404 response", X "returns status and a body for an API error key";
  picker chose `notFoundResponse`); apm, vm0#5971, vm0#6028.
- The part never isolates X's job or never reaches X's words (5 tasks): codap (only 5 parts, each repeating "... when
  the type is numeric or a date"; the numeric check is never a part of its own), vltpkg, Aperant#1846, Aperant#1443,
  PolicyEngine.
- Arm I is limited by size and literals: 9 of 22 X are over 15 lines or edited; eligible X score low when a parameter
  is filled by a literal at the copy (vm0#6081 scored 0.216: X's `ApiError[P]` against inline literal message and
  code); short generic helpers flood the top (Aperant#1443: 563 helpers over the threshold, X at rank 101).

## Reading

Splitting into parts moved more X into the pool (17 tasks against 16 for JOBSEARCH C) and P's list matched line_hint
(12), but no list beat it. What is left is split between the picker declining near matches and parts that still never
isolate X's job. Matching helper bodies deterministically adds nothing over P here. Limits: one run per arm, the CLI is
not deterministic, 22 tasks.
