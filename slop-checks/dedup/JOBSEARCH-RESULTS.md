# Finding existing functions by what they do: results (2026-12-18)

Preregistration: JOBSEARCH-PREREGISTRATION.md (f505ccc). Frozen prompts and pool rules: aa0ca98. Counts:
jobsearch-main.csv and jobsearch-dev.csv (8a07e81). No agent runs. $2.71 list price (DEV $0.60, 22 tasks $2.11),
0 errors.

## Development (6 DEV tasks, line_hint 3)

A 3, B 3, C 3, union 3. One change after the first round, no wording change: C's pool parts (A's top 50, body BM25
top 100, baseline top 100) became per-task totals taken round-robin over steps, because per-step A top 50s alone
filled the 300 cap. camunda's X is a function the diff edits, so no arm could reach it.

## Main result (22 tasks): no arm passes

| | X in final list | median list size | X in pool |
|---|---|---|---|
| baseline line_hint (code words) | 12 | | |
| A guessed names | 4 | 29.5 | |
| B nearby code + Haiku picks | 9 | 11.5 | 13 |
| C job summaries + Haiku picks | 9 | 17 | 16 |
| A or B or C | 12 | | |
| A or B or C or line_hint | 15 | | |

No arm reaches 16 of 22, so by the preregistered rule "finding by what code does" is not shown to put X in front of
the agent more often than code words, and agent runs with these lists are not proposed.

The union of the three arms finds as many tasks as line_hint (12), but not the same ones: new are Aperant#1846, apm and
huggingface_hub; lost are astronomer-cosmos, infinitechess and vm0#5971. Of the 6 tasks where X's name never appeared
in any O tool output, the union reaches 2 (vscode-objectscript in B and C, Aperant#1846 in B).

When X was in the pool, the Haiku picker chose it in 9 of 13 (B) and 9 of 16 (C).

## Why the arms missed (from the Mac's notes; sentences and summaries stay outside git)

- **astronomer-cosmos** (X `run_command`, in C's pool): one step bundled several jobs ("run a source freshness command
  in a subprocess, read the resulting JSON, push skipped statuses ..."). The picker matched the freshness and filter
  parts and chose `store_freshness_json` and similar, not the "run a command" part.
- **codap** (X `isNumericAttributeType`, in no pool): "is this attribute type numeric" appears only as a sub-clause of
  each of the five steps, never as a step of its own; A's name guesses did not hit X's name.
- **infinitechess** (X `bitLength_bisection`, in C's pool): step "count the decimal digits of a big integer" against
  X's summary "computes the number of bits of a BigInt's absolute value": a near miss (digits vs bits); the picker
  chose `abs`.
- **vltpkg** (X `getDependencies`, in both pools): the step describes checking the lockfile against the manifest as a
  whole; the picker chose `getImporterSpecs` and `removeSatisfiedSpecs`.
- **PolicyEngine** (X `_apply_ssi_exclusions`, in no pool): no step mentions the SSI income exclusions at all.

## Reading

The weak point is the step describer, not the matching: it writes steps at feature size and bundles several jobs into
one, so the small helper job that X does (run a command, check a type, count bits) is rarely a step of its own, and
the picker matches each step's main job. This is the same unit problem seen in the agents' own searches (they look for
something that replaces the whole block). Limits: one run per arm, Claude CLI output is not deterministic, 22 tasks.
