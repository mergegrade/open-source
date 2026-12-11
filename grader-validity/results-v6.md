# V6 results: GoodCodeBench approved vs unapproved patches

Run 2026-12-11 (KST) as preregistered in `V6-GCB-PREREGISTRATION.md` (with Amendment 1). Data: the authors'
gated release PeiyangLiu/GoodCodeBench-Runs (1,269 Gate-1 runs; terms accepted by the user). Scoring:
production engine, `/internal/score-file`, `noCache`, rubric 2026-12-01, judge @cf/cloudflare/clef, one
request at a time; TypeScript/JavaScript on the product path, the other 11 languages with `languageName`.
Code: `v6_prepare.py` → `v6-runs.csv`, `v6-score.mjs` → `v6-scores.jsonl`, `v6_analyze.py` →
`results-v6.json`. Patches, source files and per-run verdicts stay outside the repository (licences).

## Coverage

| | runs |
|---|---|
| Gate-1 runs | 1,269 |
| no patch (ApsimX, withheld) | 11 |
| patch deletes or renames the reviewed file (dropped) | 2 |
| patch leaves the reviewed file unchanged (after = before) | 2 |
| after file scored | **1,239** (599 resolved, 640 not) |
| after file not scored (too long for the engine) | 17 |

Informative tasks (at least one resolved and one unresolved scored run): **91**, with 1,161 runs.

## Primary (preregistered)

Conditional logistic regression by task, `resolved ~ after/10 + log(after_lines) + log1p(changed_lines)`:

| | odds ratio per 10 points | 95% CI | p |
|---|---|---|---|
| after score | 1.21 | 0.52 – 2.82 | 0.66 |

Pass needs OR ≥ 1.25 with the lower bound > 1; no effect needs the CI within 0.90–1.11. **Verdict:
inconclusive.**

## Secondary (preregistered)

1. **Within-task concordance** (resolved run's reviewed file scores higher after the patch; ties ½;
   bootstrap over tasks, 2,000, seed 20261215): **0.612, CI 0.565 – 0.662** (2,849 pairs, 91 tasks).
   After − before gives the same value, as expected (the before score is constant within a task).
2. **Static metrics** (Lizard/Pygments deltas, only `axis3.included`; lower = better):

   | measure | concordance | 95% CI |
   |---|---|---|
   | MergeGrade after score | **0.612** | 0.565 – 0.662 |
   | nloc_max_delta | 0.549 | 0.512 – 0.585 |
   | fewer lines after | 0.542 | 0.492 – 0.591 |
   | cc_mean_delta | 0.541 | 0.489 – 0.589 |
   | cc_max_delta | 0.519 | 0.486 – 0.552 |
   | dup_ratio_delta | 0.492 | 0.455 – 0.531 |

   Added to the primary model with all four deltas (86 tasks, 1,097 runs), the MergeGrade score's
   likelihood-ratio test: LR 0.26, p = 0.61 (OR per 10 = 1.26).
3. **Votes 0–3:** concordance 0.599, CI 0.559 – 0.641 (93 tasks).
4. **By path:** product path TS/JS 0.659 (CI 0.520 – 0.826, 7 tasks); research path 0.608 (0.558 – 0.657,
   84 tasks). **By category:** API design 0.630 (23 tasks), complexity 0.636 (16), duplication 0.629 (18),
   modularity 0.605 (30); testability (3) and readability (1) too few. By language, every language with ≥ 5
   tasks lies between 0.52 (Go, C/C++) and 0.69 (Java, Scala) with wide intervals (`results-v6.json`).
5. **Model fixed effects** added to the primary model: OR 0.84, CI 0.31 – 2.30.
6. **Per judge (Amendment 1):** concordance of the after score with each judge's own `passed`:
   GPT-6 Astra 0.602 (0.556 – 0.654), Claude Fable 5.2 0.594 (0.541 – 0.650), Gemini 4 Carbon 0.629
   (0.568 – 0.688); with each judge's quality score 0.578, 0.594, 0.610. No sign that the score agrees
   more with the Claude judge.
7. **Cost:** 1,356 scoring calls (100 before + 1,256 after; 1,337 scored), 11.41 M input tokens,
   27.6 min wall time one at a time (engine time 1.2 s per file). At the Workers AI list price for
   @cf/cloudflare/clef on 2026-12-11 ($0.240 per M input tokens, no charge for output): **$2.74 in all,
   about $0.002 per file.**

## Reading

- The preregistered test does not decide. The raw ordering is real and beats every static metric: in 61%
  of same-task (approved, rejected) pairs the approved patch leaves the reviewed file scoring higher,
  against 49–55% for Lizard deltas and line counts. But the primary model, which controls for file
  length and patch size, cannot separate the score from them.
- Exploratory (not preregistered): within a task the after score varies little (SD 2.4 points) and moves
  with the file's length (within-task correlation with log lines −0.69). Without covariates the odds ratio
  per 10 points is 2.8 (CI 1.6 – 5.0); with length only 3.2 (1.5 – 6.8); with patch size only 1.95
  (1.1 – 3.5); with both 1.21 (0.5 – 2.8). "Per 10 points" is far outside the 2–3 points a task's runs
  actually span, which widens the interval; the score's signal overlaps with how much the patch changed.
- Agreement is similar on both paths and for all three judges, so it is not a product-path or
  Claude-judge artefact. Model fixed effects take the odds ratio below 1 with a very wide interval: part
  of the ordering may come from telling strong models from weak ones.
- Cost is small: scoring every run of the benchmark once costs under $3.

## Limits

As stated in the preregistration: the standard is three LLM judges without human validation, only the
reviewed file is scored, 11 of 13 languages use the research path, and runs of a task share the task.
