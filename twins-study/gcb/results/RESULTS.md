# GoodCodeBench pointer check, step 1 — **inconclusive**

Run 2026-12-21 14:0x KST on the Mac mini (data there), `gcb_pointer.py` at 02d63ca unchanged, input
`gate1_1269_runs.jsonl.gz`, statsmodels 0.14.5 from the grader-validity venv. No model calls. Per-run numbers in
`out.csv` (no patch text).

```
dropped targets: {} tasks without target: []
runs 187 tasks 15; uptake 150/187 (80%)
informative tasks: 6
conditional logit OR 0.39 (95% CI 0.10-1.63)
within-task approval difference (uses - not): -0.161 (bootstrap -0.372 to +0.260); votes difference +0.07
-> inconclusive
```
(statsmodels dropped 1 group, 11 observations, with no within-group variance.)

Per task uptake / approved: RepoSense 14/14, 1 · ain 6/6, 5 · contao 7/14, 7 · diesel 10/10, 3 · duckdb 6/12, 1 ·
efcore 11/11, 0 · elasticmq 1/14, 12 · go-azure-sdk 12/14, 8 · llama.cpp 4/12, 1 · openvino 14/14, 9 · pulsar 12/12, 6 ·
scala-js 14/14, 8 · scala3 11/12, 9 · smithy-swift 14/14, 13 · tessellation 14/14, 2.

## Reading (as fixed in the preregistration)

- **Main test: inconclusive.** Only 6 tasks have both values of uses_target and of approval (8 needed), and the CI
  spans 1. GoodCodeBench neither backs nor refutes "patches that use the named function are approved more". Step 2
  (rerunning GoodCodeBench tasks with the reuse sentence) is not proposed on this basis.
- **Uptake (descriptive):** when a human reviewer's comment names an existing symbol, 80% of patches from 14 models
  use it (per model 6/8 to 14/15). This sits beside twins Amendment 3, where a `path:name` finding got 51–54% use
  from Sonnet on tasks where the agent had already missed the function. Different tasks, models and comments, so
  only a reference point.
- Why the test has little power: in 9 of 15 tasks nearly every patch used the symbol, so approval was decided by
  other things (tests, behaviour, scope). Of the 6 informative tasks, elasticmq (1 of 14 used `QueueManagerActor`,
  12 approved) pulls the estimate down; there the text match likely misses patches that send a new message to the
  actor without naming it (proxy limit, read after the run, not used to change anything).
