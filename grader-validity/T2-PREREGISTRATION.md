# T2: can the grader tell a real cleanup from a mechanical split? (preregistration)

Written 2026-12-12 KST, before any cleanup exists and before any T2 score. The user chose this step on
2026-12-12 10:50 KST (decision card "T2 정리 vs 쪼개기 검증": about US$5–15, half a day, with a
20-pair blind judgement at the end). It tests H10 in `HYPOTHESES-2-2026-12-12.md`.

Known when writing:
- E1's results (`results-e1.md`): a mechanical split raised the line-weighted score by +1.49 on 47
  files.
- T1's results.
- The 30 sampled file ids, from running the sampler. No file content was read.
- One trial `claude -p` call ("reply ok") to measure the call's overhead.

## Hypothesis

**H10:** our grader rewards size, not removed redundancy. A behaviour-preserving cleanup raises the
score no more than E1's mechanical split of the same file.

## Design change from the plan

The plan named GoodCodeBench after files. They are mostly Rust, C++, Go, C# and Java, and without a
build we cannot check that a cleanup kept behaviour. T2 instead uses E1's 60 pull-request files
(TypeScript, JavaScript, Python), which E1 already split and scored. That makes a same-file
comparison possible.

## Sample (fixed now; `t2_prepare.py sample`)

The 47 files whose E1 split (S1) succeeded, in a seeded order (`permutation`, seed 20261216). The
first 30 are: f56 f58 f31 f23 f29 f55 f14 f54 f27 f26 f36 f40 f02 f47 f24 f51 f30 f48 f32 f33 f43
f59 f11 f15 f09 f38 f03 f01 f46 f35.

## Cleanup (fixed now)

One call per file of `claude -p` on the Mac:
- Subscription; default model.
- No tools, no MCP servers, restricted mode, run in an empty temporary directory.
- The prompt is `PROMPT` in `t2_prepare.py`: remove duplicated, dead and needless code and simplify,
  without changing behaviour. Keep every exported or public name and signature. Do not move code to
  other files or add imports. Reply with the whole file in one code block.

**Validity:** a cleanup counts only if all of these hold.
1. It differs from the original.
2. It parses: TypeScript's parser for JS/TS, `ast` for Python.
3. It exports the same names. For JS/TS, `exportedNames` from E1. For Python, `__all__` if set,
   otherwise the top-level defs, classes and assignments not starting with `_`; imports do not count,
   so dropping an unused import is allowed.

A failure gets one more call. A second failure is excluded and reported with its reason. Behaviour is
not tested beyond this; the files come without their repositories' test suites.

## Engine (fixed now)

- **Which:** local `wrangler dev` on mergegrade-app `main` 7e9b032, in its own worktree, with a
  local-only token. Production is not called.
- **Check:** the first 10 sampled originals are rescored. Each must be within ±0.1 of E1's production
  score. If 3 or more are not, stop and report: E1's split scores would then not be comparable.
- **Scored:** each valid cleanup once. The engine is deterministic (`results-jitter.md`).
- **Cost:** the cleanups use the subscription; the engine's model calls cost about US$0.02 in all.
  Stop if the total would pass US$15.

## Primary analysis (`t2_analyze.py`)

For each file with a valid, scored cleanup, on the 0–100 score:

    D = (cleanup score − original score) − (split score − original score)

The split score is E1's line-weighted mean of the trimmed file and the new part file, as in E1's
`S1_weighted`. Report the mean D with a 95% CI (bootstrap over files, seed 20261216, 2,000
resamples).

**Readings:**
- **CI lower bound > 0:** "H10 refuted". The grader gives a real cleanup more credit than a
  mechanical split.
- **CI upper bound < 0:** "H10 supported". The split gets more credit than the cleanup.
- **Otherwise:** "H10 inconclusive". The grader credits the two about the same.

## Secondary (no decision)

- Mean score change of the cleanup and of the split, separately.
- Per-criterion change of the cleanup.
- Share of lines removed.
- Within each file, before and after the cleanup, using T1's token tools:
  - **duplicate windows:** 50-token windows seen at least twice;
  - **unused definitions:** definitions seen only once.
- Spearman of each of those reductions, and of lines removed, with the cleanup's score change. Does
  the grader follow removed redundancy or removed length?

## Blind human judgement (reported, no decision)

**Pairs:**
- **Choice:** 20 of the valid cleanups, chosen by a seeded permutation (seed 20261217).
- **What each pair shows:**
  - the cleanup: one file;
  - E1's split: the trimmed file and its part file.
- **Order:** A/B by a second seeded permutation (seed 20261218).

**The page:**
- It is a self-contained HTML page with no scores and no labels.
- Answers per pair: A, B or "about the same".
- At the end it shows a line to copy, for example `1A 2B 3= …`.

**The answer key:**
- It is written to `~/Programming/e1-data/t2/key.json`, outside the repository.
- Its SHA-256 is committed before the page is sent.

**Reported once the user's answers arrive:**
- the user's preferences;
- agreement between the grader's preference and the user's, over pairs where neither the user nor
  the grader says "same";
- the key's hash, checked against the committed one.

The grader prefers the side whose score change is higher. The user's judgement is not part of any
reading.

## Files

- `t2_prepare.py`: sample, cleanup and validity, judging page and key. Writes `t2-cleanups.csv`
  (statuses and counts only).
- `t2-validate.mjs`: the JS/TS validity check.
- `t2-score.mjs`: engine check and cleanup scores. Writes `t2-scores.jsonl` (scores only).
- `t2_analyze.py`: writes `results-t2.json`.
- No source, cleanup or judging page is committed.
