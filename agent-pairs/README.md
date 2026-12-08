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

## Prepare and run the main experiment (Amendment 1)

Clones (any path; defaults under `~/projects`, override with `X1_DIR_<NAME>`, e.g.
`X1_DIR_MERGEGRADE_X1_REPOS_HONOJS__HONO`), each at its base commit with dependencies installed:
mergegrade-app `422449e` (`~/projects/mergegrade-x1-app`, `npm ci`), mergegrade-analyzer
`0bfab15` (`~/projects/mergegrade-x1-repos/mergegrade-analyzer`, `npm ci`), honojs/hono
`2cbeadd` (`.../honojs__hono`, `bun install --frozen-lockfile`) and excalidraw/excalidraw
`c08be69` (`.../excalidraw__excalidraw`, `yarn install --frozen-lockfile --ignore-scripts`).
Run every step under `env -i PATH="$PATH" HOME="$HOME" USER="$USER"` (child `claude` needs
`USER` to find its login), plus `INTERNAL_TOKEN` for step 1.

```sh
node 1-make-pairs.mjs main [ids]   # pairs/<id>/{clean|messy}.<ext>, pair.json (skips built pairs)
node 4-check-tasks.mjs [ids]        # tasks-check.csv: hidden test fails on base, passes with each side's reference
node 5-calibrate.mjs [ids]          # calibration.csv, calibration/<id>.jsonl: one clean-side run per task (not data)
node 6-main.mjs [limit]             # main.csv, runs-main/: 480 trials, seeded order, resumable (re-runs harness errors, ≤ 2 times)
node 7-analyze-main.mjs             # results-main.md: the preregistered mixed model and decision
node snap.mjs <pair> <side> <dir>   # a snapshot of one side, for working on tasks by hand
```

`6-main.mjs` refuses to start until every pair is built and `tasks-check.csv` shows every task
ok on both sides. Preparation record: [`main-prep.md`](main-prep.md).
