# DT: revised dead_code and types anchors, tested on new refactor pairs (preregistration)

Status: **approved** 2026-12-13 21:18 KST by the user ("진행"), wording frozen in this commit. Nothing below has been run. The wording in "Revised
anchors" is frozen in the commit that marks this file **approved**, before any new repository is
mined; it is not changed after that.

## Why

V2c's follow-up (`results-v2c-followup.md`, exploratory) read every refactor's diff. Of the 57
refactors whose score did not rise, 13 read as misses, most in `dead_code` and `types`: deleting
unused code left `dead_code` flat or lower, a deprecated but supported key was called dead code,
string constants turned into an enum lowered `types`, explicit return types left it flat. Across all
143 pairs those two criteria did not separate refactors from controls (rose difference +1.4 points
each, CIs across 0), while analysability (+20.3) and cohesion (+15.4) did. These leads came from
V2c's data, so they are tested on pairs that V2c never touched.

## Revised anchors (TypeScript/JavaScript, Python, Java)

Questions stay. Only these anchors change; every other criterion, weight and the machine checks
stay as in mergegrade-app main 81171d0 (`src/scoring/rubric.ts`).

`dead_code`, all languages:
1. "Never-called private functions or variables, commented-out code, debugging leftovers, or near-identical blocks."
3. "Small repetitions that would be worth extracting, or one leftover unused local."
5. "No unused private code, and repetition is extracted where that helps. Exported names and code marked deprecated count as used: this file cannot show their callers."

`types`, TypeScript/JavaScript:
1. "`any` or unchecked casts hide type mismatches, or plain `string`/`number` stand in for a known set of values."
3. "Mostly precise, with a few `as unknown as` casts or loose parameters where a named type would fit."
5. "Casts appear only at validated boundaries; named types, enums or literal unions describe what the code accepts and returns, and the public API describes itself."

`types`, Python:
1. "`Any`, `cast()` or blanket `# type: ignore` hide type mismatches, the public functions have no type hints, or plain `str`/`int` stand in for a known set of values."
3. "Mostly typed, with a few `Any`, `cast()`, unexplained `# type: ignore`, or loose parameters where a named type would fit."
5. "Type hints describe the public API; `Enum`, `Literal` or named types describe known sets of values; `cast()` or `# type: ignore[code]` appear only at validated boundaries."

`types`, Java:
1. "Raw types, `Object` where a precise type is known, unchecked casts or `@SuppressWarnings(\"unchecked\")` hide type mismatches, or `String`/`int` constants stand in for a known set of values."
3. "Mostly precise generics, with a few raw types, downcasts, unexplained `@SuppressWarnings`, or constants where an enum would fit."
5. "Generics, interfaces and enums describe the public API, and casts or `@SuppressWarnings` appear only at validated boundaries."

The revised rubric runs from an unmerged mergegrade-app branch that changes only these strings
and `RUBRIC_VERSION` (so cached results never mix).

## New refactor pairs

- **Repositories:** `v2c-repos.csv` from the 145th repository on, in its seeded order. None was
  mined in V2c.
- **Mining:** `v2c-mine.mjs` rules unchanged; stop at 600 refactor candidates or 200 more
  repositories (V2c Amendment 2's stop and cut).
- **Labels:** Aside CLI, as V2c Amendment 2 and 2a: V2b's question and rules word for word, V2's
  40 audited items mixed in unmarked, seed 20261225, 16 files of 40. One line is added to each
  file: "Answer from the text only; do not use tools or search." Agreement on the 40 audited items
  must be ≥ 85%, or DT stops.
- **Pairs:** V2's `pairs()` with V2c's caps (≤ 15 per repository, ≤ 400), seed 20261225. Fewer
  than 130 pairs → DT stops and reports the count.

## Scoring

Local `wrangler dev` only, no production call, `noCache`. Each file change's before and after are
scored twice: with main 81171d0 (current) and with the branch (revised). Engine check first: 30
V2c files with the current rubric within 0.1 of `v2c-scores.jsonl`; 3 or more off → stop.
Cap: $8 for everything below.

## Primary (each criterion on its own)

For c in {dead_code, types} and each rubric, the rose difference = share of refactors whose c
rose − share of controls whose c rose (V2's measure). The test is **revised − current**, with a
95% CI by bootstrap over refactor commits (2,000 resamples, seed 20261225), each criterion at
97.5% (two criteria).

- **better** for c: CI lower bound > 0.
- **no gain** for c: anything else. Absolute differences for both rubrics are reported.

## Guards (all must hold before any production change)

- **G1, total score:** rose difference of the score, revised − current, CI lower bound > −3 points.
- **G2, V3 (Java experts):** same-size concordance rescored with the revised rubric, revised −
  current, bootstrap of files as in WEIGHTS-PREREGISTRATION, lower bound > −0.02.
- **G3, V4 (reviewer flags):** within-PR concordance, revised − current, paired bootstrap over PRs
  as in WEIGHTS-PREREGISTRATION, lower bound > −0.03.
- **G4, V1 (behaviour-neutral edits):** with the revised rubric, ≥ 95% of V1's edited files stay
  within 2 points of their original.

Descriptive only: the other six AI criteria's mean change between rubrics on the new pairs; the
revised rubric on V2c's 143 pairs (where the leads came from, so not a test).

## What follows (fixed now)

- A criterion is **better** and G1–G4 hold → propose a mergegrade-app PR with that criterion's
  revised anchors and a new `RUBRIC_VERSION` (every cached file is rescored on its next run). The
  user decides on merge and deploy.
- **no gain**, or any guard fails → the current anchors stay; the result is recorded.
- Both criteria **better** but a guard fails → nothing changes; the failing guard is reported.

## Limits

- The leads were read by Claude from diffs, not by the repositories' maintainers.
- Labels come from Aside; refactors are chosen by commit subject words.
- One revision is tested. If it fails, a different wording would need a new preregistration and
  new pairs.

## Addendum A: criterion-level change (2026-12-13 22:15 KST, before any DT pair is scored)

Approved by the user ("1번을 사전등록 하고"). It adds an analysis to scores DT already makes and
changes nothing above. The lead comes from V2c's exploratory follow-up
(`results-v2c-followup.md`): among the eight AI criteria only analysability (rose difference
+20.3 points) and cohesion (+15.4) separated refactors from controls; the score gave +17.5.

On DT's new pairs, **current rubric only** (main 81171d0; the revised anchors touch neither
criterion, but the current rubric is the one in production):

- **A1, each of analysability and cohesion:** rose difference (share of refactors whose criterion
  rose − share of controls whose criterion rose), 95% CI by bootstrap over refactor commits (2,000,
  seed 20261226). **Confirmed** for that criterion if the CI lower bound > 0.
- **A2, against the score:** criterion rose difference − score rose difference, same bootstrap
  (paired within resamples). **Larger than the score** if the CI lower bound > 0; otherwise
  reported as not larger.
- Secondary, reported for all eight AI criteria and file length: rose, fell and net (rose − fell)
  differences with CIs, as in `results-v2c-followup.md` part B.

What follows: both criteria confirmed → a mock-up of the PR comment showing per-criterion changes
(for example "analysability ↑, cohesion ↑") beside the score, for the user to review before any
code. Not confirmed → nothing changes and the total stays the only change shown.
