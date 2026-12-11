# V6d: does scoring only the changed code separate approved patches beyond size? (preregistration)

Written 2026-12-12 KST, before any changed-code score exists. The user chose this step on
2026-12-12 07:30 KST (decision card "바뀐 부분 중심 채점 (2단계)"). Known when writing: V6, V6b and
V6c results (file scores, per criterion). Not known: any score from the two modes below.

## Why

V6's primary test could not separate the file score from length and patch size (OR per 10 points
1.21, 0.52–2.82). V6c showed the length effect is not the `file_length` criterion: the eight judged
criteria alone also fail the test (1.04, 0.48–2.22) and follow length within a task (ρ −0.16;
cohesion −0.29, analysability −0.34). The gate experiment showed that pushing an agent to raise a
whole-file score makes it refactor outside the task. Both point at the same question: does the
judge separate approved from rejected patches when it is asked about the changed code, not the
whole file?

## Engine (fixed now)

mergegrade-app branch `claude/project-thread-slp3yq`, commit 8fe0ee7, run locally with
`wrangler dev` (Workers AI binding, same model `@cf/cloudflare/clef`, rubric 2026-12-01, same anchors
and language names as V6). Production is not changed or called. The only change: the operator
endpoint takes an optional unified diff `changes`; with it the judge's state carries the diff and
each question's scope reads "Judge only the code that the change in the state's `changes` field adds
or modifies, as it now stands in `source`; the rest of `source` is context". Without it the request
is byte-for-byte the production request.

Setup check before any changed-code request: 30 after files (seeded draw, seed 20261212) scored in
the ordinary mode must reproduce their V6 score within 0.1 points. More than 2 of 30 off → stop,
report, no V6d scoring.

## Score modes (fixed now)

For every after file V6 scored (1,239), the diff is `git diff --no-index -U3` of the task's before
file and the run's after file, headers dropped. Both modes use the eight judged criteria only, with
production weights (cohesion 3, analysability 3, naming 2, error_handling 2, types 2, testability 2,
comments 1, dead_code 1), mapped to 0–100 as the engine does. `file_length` and `unchecked_casts`
are left out: they measure the whole file by construction.

| id | what the judge sees | role |
|---|---|---|
| **change** | the whole after file plus the diff; scope = changed code | **primary** |
| excerpt | only the after file's changed regions ±10 lines (gaps shown as `...`), as an ordinary file | secondary |
| file | V6's stored judgment of the whole after file, same eight criteria (= V6c `llm_only`) | reference |

A run is analysed only if all three exist (dropped runs are counted and reported).

## Analyses

Same code, pairs, bootstrap (2,000 over tasks, seed 20261215) and subsets as V6, V6b and V6c
(`v6_analyze.py`, `v6b_analyze.py`):

1. **Primary (change):** the V6 primary test, conditional logit by task,
   `resolved ~ score/10 + log(after_lines) + log1p(changed_lines)` on all informative tasks.
2. All-pairs concordance, size-matched concordance and within-task Spearman ρ with log(lines), for
   each mode.
3. Paired difference in all-pairs concordance, change − file and excerpt − file, same pairs,
   bootstrap over tasks; also in V6b subsets 1, 2a, 2b and 3.
4. The V6b table (subsets 1, 2a, 2b, 3) for each mode.

## Readings (fixed now)

- **Pass (change):** OR per 10 points ≥ 1.25 with the 95% CI lower bound > 1, ≥ 50 informative
  tasks (V6's rule). Then changed-code scoring separates approved patches beyond size, and it is the
  engine change to prototype for pull requests (PR comment and gate shown as a mock-up first).
- **No effect:** CI within 0.90–1.11. Otherwise inconclusive.
- **Less tied to length:** within-task |ρ| with log(lines) of change below 0.10 (file: 0.16).
  Descriptive, reported either way.
- **Not worse:** the change − file concordance difference has a CI lower bound above −0.03. If the
  primary test fails but this holds and ρ falls, changed-code scoring is still preferred for the
  gate (same signal, less pull toward length); if it does not hold, it is not.
- excerpt is secondary: it can support but not replace a reading of change. If only excerpt passes,
  that is reported as a lead for a new preregistration, not as a pass.

Every mode and subset is reported whatever it shows. No multiplicity correction.

## Cost and run

About 2,500 judge requests plus 30 checks; V6 cost US$2.74 for 1,356 files, the change mode sends
the diff as well, so about US$4–6 in all. Stop if the running cost passes US$10. Mac mini, one
request at a time, after the gate experiment (finished). Code: `v6d-score.mjs` (tests
`v6d-score.test.mjs`) → `v6d-scores.jsonl`; `v6d_analyze.py` → `results-v6d.json`, `results-v6d.md`.
As V6: patches and source are never committed; only scores and aggregates.
