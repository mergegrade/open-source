# X1: do coding agents change better-scored code more cheaply?

A minimal-pair experiment: the same repository, the same task and the same file size, with only
the code's MergeGrade score changed. A coding agent (Claude Code, headless) does each task on both
versions, and we compare what it spent (tokens, turns, file re-reads, lines edited) and whether
it passed a hidden test. Design and rules: [`PREREGISTRATION.md`](PREREGISTRATION.md).

## Run the pilot

Node 20+, the Claude Code CLI signed in, a clone of mergegrade-app containing commit `422449e`
with `npm ci` done, and an operator token for the scorer (step 1 only).

```sh
INTERNAL_TOKEN=... node 1-make-pairs.mjs <mergegrade-app>   # pairs/<id>/messy.ts, pair.json
node 2-run.mjs <mergegrade-app> [limit]                     # pilot.csv, runs/<id>.jsonl (resumable)
node 3-analyze.mjs                                          # results-pilot.md
npm test                                                    # harness tests
```

`tasks/<id>/` holds each task, its hidden test and the reference change that showed the test is
passable.
