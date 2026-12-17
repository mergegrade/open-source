# AI slop check 1, run 2 (Amendment 2): what the results mean (2026-12-17)

`slop2-results.md` is generated (`SLOP_RUN=2 node slop1-run.mjs analyze`); this note explains it.
Rule: SLOP1-PREREGISTRATION.md, Amendment 2. This was the one allowed revision, so the result is final.

## Decision: not shown, fixed by time

A set passes only when precision ≥ 90%, planted exact copies found ≥ 80% **and** p95 of (depth-1 fetch +
that set's jscpd run) ≤ 25 s. The p95 is 26.6 s at t100 and 26.5 s at t50 (8 of 133 PRs over 25 s), so
neither set passes whatever the labels say. No second labeller was run: it cannot change the decision.

What improved over run 1:

| Measure | Run 1 | Run 2 |
|---|---|---|
| Planted exact copies found, t100 / t50 | 9/30 / 12/30 | 29/30 / 29/30 |
| Planted renamed copies found, t100 / t50 | – | 8/30 / 17/30 |
| Time p95 | 180 s (blobless clone) | 26.6 s / 26.5 s (per set) |
| Precision, Claude only, t100 / t50 | 11/34 (32%) / 50/117 (43%) | 20/28 (71%) / 47/75 (63%) |
| Truncated PRs | 2.4% | 0.8% |

The one planted miss is a 30-line function from a `.tsx` file planted into a `.ts` file
(KanCraft/kanColleWidget); not investigated.

## Why time fails

Two kinds of PR make the tail: FastGPT (4 PRs) where jscpd takes about 225 s per set once files over 1,000
lines are no longer skipped, and two depth-1 fetches over 450 s (ag-grid/ag-charts, liam-hq/liam). p50 is
2.5 s per set.

## Precision, first labeller only (not final)

Claude's blind labels (`slop2-labels-claude.csv`, 82 items from 29 PRs): extract 44, no 34, call 4.
Most wrong flags are boilerplate that follows an existing pattern: transport adapters in kunkunsh/kkrpc
(14 items, 4 correct) and lc-cn/onebots (5 items, 0 correct), command classes in sibling plugins, parallel
JSX with different bindings. `within_pr` clones: 28 of 42 correct; `existing`: 20 of 40.

## Exploratory only (not a result)

- Leaving out files under an `adapters/` directory gives t100 19/22 (86%) and t50 44/66 (67%), Claude's
  labels: still under 90%.
- Agent PRs are not clearly flagged more often than human PRs (t50: agent merged 19%, closed 30%,
  human 19%; intervals overlap), as in run 1.

## What this leaves

The preregistration allows no further revision, so check 1 stays unshown. Exact-copy recall now works,
which is what the existing repository duplication metric (`src/duplication.mjs`) also needs: its jscpd
1,000-line and one-format limits are a separate fix candidate, outside this check.
