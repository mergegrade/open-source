# X1 main experiment: preparation record (2026-12-08)

What was built under Amendment 1 before any main run. No main run has started.

## Repositories

| Key | Repository | Base commit | Clone | `npm test` at base |
|---|---|---|---|---:|
| app | mergegrade/mergegrade-app | 422449e | `~/projects/mergegrade-x1-app` | 2 s |
| analyzer | mergegrade/mergegrade-analyzer | 0bfab15 (main) | `~/projects/mergegrade-x1-repos/mergegrade-analyzer` | 2 s |
| hono | honojs/hono | 2cbeadd (X2 base) | `~/projects/mergegrade-x1-repos/honojs__hono` | 12 s |
| excalidraw | excalidraw/excalidraw | c08be69 (X2 base) | `~/projects/mergegrade-x1-repos/excalidraw__excalidraw` | 32 s |

Public repositories by the amendment's rule: the X2 list (28 repositories in `x2-changes.csv`),
alphabetical, TypeScript only (most source files `.ts`/`.tsx` at the X2 base). eslint/eslint
(1501 JS vs 12 TS files) is alphabetically first but JavaScript. excalidraw/excalidraw is the
first TypeScript repository and facebook/react (3846 JS vs 500 TS) is skipped as JavaScript;
honojs/hono is the second. Both run `npm test` (with `CI=true`, one run, timed on this Mac)
well under 2 minutes, so no further repository was timed.

Commands per repository (`x1.REPOS`): hidden tests go to `test/x1-hidden.test.ts` (app, vitest),
`test/x1-hidden.test.mjs` (analyzer, `node --test`), `src/x1-hidden.test.ts` (hono, vitest
project `main`) and `packages/x1-hidden.test.ts` (excalidraw, vitest). Type checks: app
`npm run typecheck`; analyzer `npx tsc -p jsconfig.json` (its `npm run typecheck` also runs
pyright, which is not installed); hono `tsc --noEmit` on `tsconfig.build.json` and
`tsconfig.spec.json` (its root `tsconfig.json` has `"files": []`, so the `tsc --noEmit` in its
`npm test` checks nothing); excalidraw `npx tsc`. The prompt's finishing line names these.

## Pairs (scores from `/internal/score-file`)

| Pair | Repo | File | Direction | Clean | Messy | Gap | Lines c/m | Comments c/m | Attempt |
|---|---|---|---|---:|---:|---:|---|---|---:|
| D | app | src/metrics/point-rates.ts | degrade | 85.6 | 68.9 | 16.7 | 156/169 | 29/29 | 1 |
| E | app | src/feedback/render.ts | degrade | 83.5 | 67.2 | 16.3 | 185/171 | 31/31 | 1 |
| F | analyzer | src/osv.mjs | degrade | 85.1 | 65.3 | 19.8 | 182/200 | 82/81 | 1 |
| G | analyzer | src/analyze.mjs | degrade | 83.1 | 66.8 | 16.3 | 169/184 | 66/63 | 1 |
| H | hono | src/middleware/cors/index.ts | degrade | 76.8 | 63.5 | 13.3 | 162/174 | 47/47 | 1 |
| I | excalidraw | packages/math/src/point.ts | degrade | 76.9 | 61.7 | 15.2 | 264/289 | 110/110 | 2 |
| J | hono | src/middleware/method-override/index.ts | refactor | 71.8 | 59.9 | 11.9 | 157/146 | 39/37 | 1 |
| K | hono | src/utils/accept.ts | refactor | 77.2 | 65.1 | 12.1 | 258/266 | 19/19 | 2 |
| L | hono | src/utils/html.ts | refactor | 68.2 | 57.5 | 10.7 | 200/182 | 23/21 | 2 |
| M | excalidraw | packages/excalidraw/clients.ts | refactor | 74.7 | 62.9 | 11.8 | 287/261 | 14/14 | 1 |
| N | excalidraw | packages/excalidraw/components/Stats/utils.ts | refactor | 76.5 | 66.3 | 10.2 | 269/253 | 13/12 | 2 |
| O | excalidraw | packages/element/src/image.ts | refactor | 74.0 | 62.5 | 11.5 | 167/153 | 14/14 | 1 |

Per repository: app 2, analyzer 2, hono 4, excalidraw 4. Not the pilot's files.

How files were chosen (my choice; the amendment does not name files): candidates were source
files of 120–450 lines with exports and an existing test importing them, scored with the
production engine. Neither mergegrade-app (lowest 71.3) nor mergegrade-analyzer (lowest 80.1)
has a file under 70, so all six refactor pairs come from hono and excalidraw; each public
repository also has one degrade pair.

**Refactor candidates that failed all 3 attempts** (left out, as the pilot rule says; the slot
was then filled with the next candidate file):

| Repo | File | Score | Attempts |
|---|---|---:|---|
| hono | src/utils/url.ts | 60.7 | gap 3.5, 5.7, 4.7 |
| hono | src/utils/body.ts | 62.2 | gap 6.8, 5.3, 6.6 |
| hono | src/validator/validator.ts | 54.2 | gap 1.4, 0.9; comment lines off |
| excalidraw | packages/math/src/ellipse.ts | 65.4 | gap 3.6, 3.8, 3.8 |
| excalidraw | packages/excalidraw/data/json.ts | 65.8 | gap 0.0, 0.2, 1.7 |
| excalidraw | packages/excalidraw/i18n.ts | 62.8 | gap 0.5, 0.0, 0.9 |
| excalidraw | packages/excalidraw/components/TTDDialog/utils/TTDStreamFetch.ts | 59.3 | gap 9.5, 8.8; tests failed |

13 refactor candidates were tried to get 6 pairs. Degrade pairs: 6 of 6 candidates kept
(one needed a second attempt). The refactor pairs are therefore a selected subset: files where
Claude Code's refactor happened to move the score by ≥ 10 within the size rule.

## Tasks

48 tasks (`tasks/D1`–`O4`), each with `task.md`, a hidden test and two reference changes,
`reference-clean.patch` and `reference-messy.patch` (the pilot had one). `4-check-tasks.mjs`
checks, on both sides: the hidden test fails on the base; with that side's reference the
hidden test and the type check pass; the reference changes only the pair file and at least 15
lines in at least 2 functions (functions found by a declaration scan, `x1.referenceShape`);
`task.md` names none of the non-exported functions the reference touches. Results:
`tasks-check.csv`.

Several messy (or original) files hold their logic in one long function, so the messy-side
references meet "≥ 2 functions" by adding a helper next to it. The rule was kept as written for
both sides.

## Calibration (not data)

One clean-side run per task (`calibration.csv`, raw runs in `calibration/`). **No task used
fewer than 3 turns, so none was replaced.** Turns 7–27 (median 16); all 48 passed the hidden
test and type check; 46 also passed the full suite. Mean per run: 254k input tokens, US$0.19 at
list price, 101 s of agent time (the pilot's tasks: 37 s).

Re-runs, all for reasons outside the task rule: N1 hit the 15-minute limit and I2 left the CLI
hanging after starting the test suite in the background, both while four calibration processes
and the task checks ran in parallel (load average 40–50); E1's first run failed the hidden test
only because of the "need/needs" wording (see Known limitations). Their first rows are kept in
`logs/calibration-parallel-pass.csv` (N1, I2) and as the first E1 row of `calibration.csv`; the
table shows each task's latest run. From then on everything ran one process at a time.

| Task | Turns | Passed | Suite | Input tokens | Agent s |
|---|---:|---:|---:|---:|---:|
| D1 | 23 | 1 | 1 | 454996 | 129 |
| D2 | 16 | 1 | 1 | 226500 | 71 |
| D3 | 19 | 1 | 1 | 210290 | 85 |
| D4 | 19 | 1 | 1 | 283064 | 76 |
| E1 | 20 | 1 | 1 | 524567 | 60 |
| E2 | 23 | 1 | 1 | 445744 | 127 |
| E3 | 13 | 1 | 1 | 229977 | 64 |
| E4 | 16 | 1 | 1 | 236783 | 94 |
| F1 | 18 | 1 | 1 | 335216 | 85 |
| F2 | 17 | 1 | 1 | 263702 | 53 |
| F3 | 27 | 1 | 1 | 532145 | 112 |
| F4 | 16 | 1 | 1 | 229317 | 45 |
| G1 | 18 | 1 | 1 | 330580 | 68 |
| G2 | 11 | 1 | 1 | 205031 | 74 |
| G3 | 21 | 1 | 1 | 218619 | 76 |
| G4 | 12 | 1 | 1 | 244739 | 60 |
| H1 | 19 | 1 | 1 | 253558 | 206 |
| H2 | 15 | 1 | 1 | 225277 | 162 |
| H3 | 12 | 1 | 1 | 229996 | 151 |
| H4 | 19 | 1 | 1 | 251152 | 152 |
| I1 | 9 | 1 | 0 | 150370 | 223 |
| I2 | 14 | 1 | 1 | 251610 | 87 |
| I3 | 11 | 1 | 1 | 219693 | 69 |
| I4 | 13 | 1 | 1 | 232653 | 76 |
| J1 | 21 | 1 | 1 | 176975 | 183 |
| J2 | 23 | 1 | 1 | 279299 | 216 |
| J3 | 16 | 1 | 1 | 221734 | 123 |
| J4 | 15 | 1 | 1 | 198838 | 216 |
| K1 | 21 | 1 | 1 | 324953 | 76 |
| K2 | 13 | 1 | 1 | 197889 | 52 |
| K3 | 19 | 1 | 1 | 257962 | 79 |
| K4 | 19 | 1 | 1 | 273811 | 60 |
| L1 | 20 | 1 | 1 | 314324 | 70 |
| L2 | 14 | 1 | 1 | 191254 | 58 |
| L3 | 20 | 1 | 1 | 321143 | 68 |
| L4 | 17 | 1 | 1 | 226749 | 64 |
| M1 | 10 | 1 | 1 | 210768 | 75 |
| M2 | 14 | 1 | 1 | 260180 | 86 |
| M3 | 11 | 1 | 1 | 189525 | 80 |
| M4 | 10 | 1 | 1 | 201888 | 57 |
| N1 | 10 | 1 | 1 | 183751 | 68 |
| N2 | 10 | 1 | 0 | 236406 | 443 |
| N3 | 7 | 1 | 1 | 119807 | 50 |
| N4 | 14 | 1 | 1 | 254945 | 62 |
| O1 | 11 | 1 | 1 | 216403 | 76 |
| O2 | 11 | 1 | 1 | 214829 | 75 |
| O3 | 9 | 1 | 1 | 200543 | 67 |
| O4 | 9 | 1 | 1 | 138621 | 52 |

## Main run estimate

480 trials, one at a time: about 80–100 s of agent time each (calibration without parallel
load: 50–90 s) plus 5–60 s of snapshot, hidden test, type check and suite (excalidraw is
slowest), so **about 15–18 hours** in all, and about **US$90–100** at list price (billed to the
Claude Code subscription, as in the pilot). Pair generation and calibration so far: about
US$15 at list price.

## Deviations and readings to confirm

- `env -i` now also passes `USER` (and `LOGNAME`): without it the child `claude` reported "Not
  logged in" on this Mac.
- Excalidraw runs get `CI=true` so its `vitest` runs once instead of watching.
- The main model is as preregistered: `log(inputTokens) ~ clean + (1 | task)` (side fixed, task
  random intercept), REML, 95% CI with t on (tasks − 1) df (`main-analysis.mjs`). A random side
  slope per task, `(1 + clean | task)`, is reported as a labelled sensitivity analysis, not used
  for the verdict. Pair is not a separate level.
- The harness's own test runs in hono and excalidraw (not the agent's) use at most 2 vitest
  workers, to keep the Mac usable (excalidraw also needs `--minWorkers=1`).
- Calibration first ran in four parallel processes (separate work directories, `X1_RUN_DIR`);
  at the owner's request it was cut to one process at a time. Main runs are one at a time.

- Harness errors in the main run are re-run automatically when `6-main.mjs` is started again
  (the preregistration allows re-running for a harness error and for no other reason): at most
  2 re-runs per trial; every attempt stays in `main.csv` with its `attempt` number and in
  `runs-main/` (`<id>-attempt<n>.jsonl`); the analysis uses each trial's latest attempt and
  reports how many trials were re-run. A trial still failing after 3 attempts stays a harness
  error and is left out, as in the pilot.

## Known limitations

- **Refactor-pair selection bias.** 7 of 13 refactor candidates failed the score gap of 10 in all
  3 attempts; the 6 kept are files where the refactor happened to clear it.
- **Direction confounded with repository.** All refactor pairs are in hono and excalidraw
  (mergegrade-app and mergegrade-analyzer have no file under 70); all four app/analyzer pairs
  are degrade pairs. The direction split is also a repository split.
- **"≥ 2 functions" on messy sides.** Where the messy (or original) file holds its logic in one
  long function, the messy-side reference meets the rule by adding a helper function.
- **References that break existing tests.** For 11 tasks the existing suite fails with the
  reference on both sides, because existing tests pin the old output (e.g. `deepEqual` on the
  whole result): E1, F1–F4, H4, K2, K3, K4, M1, N1. To make `npm test` pass the agent must also
  update those tests. Pass is defined by the hidden test and the type check, as preregistered;
  the full suite is recorded separately.
- **Hidden-test fix after calibration.** E1's hidden test first required the plural "(1 need
  attention)"; the task text does not fix the singular, so the test now accepts "need" or
  "needs". E1 was checked and calibrated again with the new test.

Main runs executed on Mac mini (Apple M4, macOS 26.5.2), started 2026-12-08.
