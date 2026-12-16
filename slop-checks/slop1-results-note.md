# AI slop check 1: what the results mean (2026-12-16)

`slop1-results.md` is generated; this note explains it. Rule: SLOP1-PREREGISTRATION.md.

## Decision: not shown, fixed by planted recall

A set passes only when precision ≥ 90% **and** planted exact copies found ≥ 80%. Planted recall is 9/30
(30%) at t100 and 12/30 (40%) at t50, so neither set can pass whatever the labels say. The second labeller
and the user's tie-breaks can change the precision estimate, not the decision. Time also fails (p95 180 s
against 25 s); truncation passes (2.4%).

## Precision, first labeller only (not final)

The preregistered final label needs two labellers plus the user's tie-breaks. The second labeller
(OpenAI `gpt-6.2-sol`) could not run: the API account has no credits (HTTP 429 `credit_balance_exhausted`).
With Claude's blind labels alone (`slop1-labels-claude.csv`, 120 items):

| Set | Items | call or extract | Precision |
|---|---|---|---|
| t100 | 34 | 11 | 32% |
| t50 | 117 | 50 | 43% |

Labels: no 70, extract 47, call 3. Items cluster in few PRs (25 PRs; the0#84 alone gives 23, of which 1 is
correct). `existing` clones: 29 of 52 correct; `within_pr`: 21 of 68.

## Why planted copies were missed (30 exact copies)

| Cause | Missed at t50 | Note |
|---|---|---|
| Target file over 1,000 lines | 6 | jscpd skips files over `maxLines` (default 1,000) and over 100 kB. |
| Different file formats (ts/tsx, js/ts, cjs/tsx) | 5 | jscpd compares only within one format. |
| Short or mostly docstring function (8 to 14 lines) | 7 | Under the token minimum; by design. |
| Found | 12 | t100 found 9. |

Among copies in the same format into files of 1,000 lines or less, t50 found 12 of 19 and t100 9 of 19.
The first two causes are detector limits that also apply to the existing repository duplication metric
(`src/duplication.mjs` uses the same jscpd defaults).

## Exploratory only (looked at after labelling; not a result)

- Removing clones whose either side is under `examples/`, `example-bots/`, `scripts/`, `templates/`,
  `files/`, `demos/` or `visual-tests/` leaves t100 11 of 11 correct and t50 50 of 81 (62%), Claude's labels.
  Most remaining t50 misses are per-model code in ML repositories and parallel JSX.
- Agent PRs were not flagged more often than human PRs (t50: agent merged 24%, closed 12%, human 21%), so a
  neutral label is the preregistered wording if the check is ever shown.

## Allowed next step

One revision, preregistered as an amendment and run on a fresh sample. Candidates: `maxLines`/`maxSize` raised,
one token format for ts/tsx/js/jsx/mjs/cjs, example/template/script paths excluded, the neighbour file set
cut or cached to meet 25 s, planted functions sized to the threshold (at least the token minimum).
