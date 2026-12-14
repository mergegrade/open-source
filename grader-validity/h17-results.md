# H17 step 1 results: new code that duplicates existing code is rare (decision: drop the reuse-hint arm)

Run 2026-12-14 KST in a cloud session, as preregistered in `h17-preregistration.md` (dc20633, committed
before any sampled PR went through the finder). Cost US$0. Data: `h17-prs.csv`, `h17-blocks.csv`,
`h17-review-todo.csv`, `h17-review-cloud.csv` (ids, paths, line numbers and verdicts only).

## Decision

**`rate × precision` = 3.26% × 20% = 0.65%, below 5% → drop the reuse-hint arm from W6.**
The rate alone (3.26%, Wilson 95% 2.21–4.76%) is already below 5%, so no reading result could reach the
threshold: even if every flagged block were a `call`, the product would be 3.26%.

## Numbers

| | PRs |
|---|---|
| Sampled | 1,050 (3 rounds; 350 each TypeScript, JavaScript, Python groups) |
| Skipped, base over 3,000 source files (`repo_too_large`) | 282 (72 repositories) |
| Skipped `too_large` / errors | 0 / 0 |
| Analyzed (`ok`) | 768 (201 repositories) |
| With at least one source block | **25 (3.26%)**, from 19 repositories |
| With at least one test block | 40 (5.21%, Wilson 3.85–7.01%) |

Blocks found: 136 source, 92 test. By round: r1 3/239, r2 4/189, r3 18/340. By group: JavaScript 12/302,
Python 8/281, TypeScript 5/185.

**Reading.** Only 25 PRs were flagged, so the review list holds all 25 (one block each), and all 25 fall in
the cloud's 40-item overlap. Cloud reading (blind; Aside's not yet run): `call` 5, `extract` 12, `no` 8.
Precision 5/25 = **20%** (Wilson 8.9–39.1%). Counting `extract` too: 17/25 = 68%, product 2.2%, still
below 5%.

- `call` (5): a seeded `rng` copied from an exported lib function (2, same repository), a `makeGetType`
  copy in a new plugin, a module-level `formatDuration`, a sibling script's `read_inputs`.
- `extract` (12): mostly helpers private to a CLI or route script (importing would run the script), a
  method of another class, and three PRs that created a shared module but left the old copy in place.
- `no` (8): framework boilerplate (language configs, schema declarations, modal footers), templates meant to
  be separate copies, an ASCII logo, and one tokenizer artifact (two docstring tables' dash rows).

## Deviation from the preregistration

The preregistration has Aside read all listed blocks and compute agreement on the 40-block overlap. Because
the rate alone settles the decision, Aside's reading cannot change it. The prompt is ready at
`grader-validity/h17-review-aside-prompt.md` in the project files (25 blocks, GitHub links only) in case
agreement numbers are wanted; the recommendation is to skip it and keep the Mac mini for W2/W4.

## Limits

- 27% of sampled PRs were skipped as `repo_too_large`. Large repositories may duplicate more (more code to
  copy from), so the rate is for repositories with up to 3,000 source files.
- A lower bound, as preregistered: renamed or rewritten copies, copies under 60 tokens, and the same job
  written differently are not found.
- Test code duplicates existing test code a little more often (5.2% of PRs), but a reuse hint for tests was
  not part of H17.
- Development check on our own repository (mergegrade-app, 2 of the last 40 commits flagged, both real)
  is not part of the sample.

## What this means for W6

Run W6 with the in-work check only (H11/H12, 30 runs), as the plan's branch says. H17's premise (that
agents often re-implement what already exists) is not supported by these merged human and agent PRs at
this token-level definition.
