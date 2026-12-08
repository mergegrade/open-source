# Can a rubric catch defects? (defect study, 2026)

Follow-up to [`../validity-study`](../validity-study), which found that MergeGrade's file score does
not predict later bug fixes once size is controlled. This study builds a ground truth of real
bug-inducing pull requests and tests new, diff-level criteria against it. The plan, thresholds and
stop rules are in [`PREREGISTRATION.md`](PREREGISTRATION.md), committed before any data.

## Steps

| Step | Script | Writes | Needs |
| --- | --- | --- | --- |
| 1 | `1-pool.mjs` | `pool.jsonl` (not committed) | `GITHUB_TOKEN` |
| 2 | `2-szz.mjs` | `prs.csv`, `candidates.csv` | `GITHUB_TOKEN` |
| 3 | judged by hand | `labels.csv` (`repo,pr,fixSha,verdict,reason`) | — |
| 4 | `4-e3-analyze.mjs` | `results-e3.md` | — |
| 7 | `7-splits.mjs` (E7) | `e7/*.json`, `e7-events.csv`, `e7-units.csv` | git, disk for bare clones |
| 8 | `8-e7-analyze.mjs` (E7) | `results-e7.md` | — |

Steps 1 and 2 resume where they stopped. `npm test` runs the logic tests.
