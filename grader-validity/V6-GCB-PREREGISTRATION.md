# V6: do patches that a maintainability review panel approves score higher? (GoodCodeBench) — preregistration

Registered 2026-12-11 (KST), before any GoodCodeBench patch was downloaded or scored. The user
asked for it on 2026-12-11 14:35 KST ("1번을 사전등록부터 해서 진행하고, 비용과 유지보수성
검증해보자"). Seen before writing this: the benchmark's GitHub repository (task metadata,
`leaderboard/axis3_runs.csv` with each run's vote count and Lizard deltas, counts only) and the
paper. No MergeGrade score of any GoodCodeBench file exists yet.

## Source

GoodCodeBench (Liu et al., arXiv:2612.07307, v4 2026-12-09; MIT; github PeiYangLiu/GoodCodeBench,
HF PeiyangLiu/GoodCodeBench). 100 tasks from real pull-request reviews asking for a
behaviour-preserving maintainability change (modularity 33, API design 25, duplication 20,
complexity 18, testability 3, readability 1), 91 repositories, 13 languages, 14 models × 100 runs.
1,269 runs pass Gate 1 (build, scope, existing tests). Each has the vote of three LLM judges
(GPT-6 Astra, Claude Fable 5.2, Gemini 4 Carbon): **resolved** = 3/3 approve (611), otherwise
a "green-test trap" (658). The judges are not validated against people (stated by the authors):
this study checks agreement with a second, independent automatic standard, not with ground truth.

## Data status at registration

The per-run candidate patches are not in the public GitHub repository (88de5f0) or the Hugging
Face dataset (checked 2026-12-11): only `axis3_runs.csv` (votes, reviewed file, Lizard deltas) is
released. The patches will be requested from the authors; this plan applies to them unchanged.
If the authors release patches for only part of the runs, the analysis uses those and reports
which.

## Unit and score

- **Unit:** one Gate-1-passing run (model, task), as listed in `axis3_runs.csv`, with its
  `reviewed_file` (the file the reviewer commented on).
- **Before:** the reviewed file at the task's `start_sha`. **After:** the same file with the
  run's candidate patch applied (only that file's hunks). Runs whose patch deletes or renames the
  reviewed file, whose patch does not apply, or whose file the engine does not score (too long),
  are dropped and counted per outcome group.
- **Scoring:** the production engine through `/internal/score-file` with `noCache: true`
  (rubric 2026-12-01, judge model @cf/cloudflare/clef; both recorded per row). TypeScript and
  JavaScript files take the product path. Every other language takes the research path with
  `languageName` (D-125, used in V3 for Java): Rust, C++ (also `.h`/`.hpp` and the benchmark's
  "C/C++" files), C (`.c`), Go, C#, Java, Scala, Kotlin, PHP, Swift, Ruby. The rubric is not
  changed during the study.
- Because the before score is the same for every run of a task, within a task the after score
  and the change (after − before) carry the same information. The analysis is within task.

## Primary analysis

Conditional logistic regression stratified by task:
`resolved ~ after_score/10 + log(after_lines) + log1p(changed_lines_in_reviewed_file)`,
on tasks with at least one resolved and one unresolved scored run (informative tasks).

- **Pass:** odds ratio per 10 points ≥ 1.25 with the 95% CI lower bound > 1, and ≥ 50
  informative tasks.
- **No effect:** 95% CI within 0.90–1.11. Otherwise inconclusive.
- Fewer than 50 informative tasks: no verdict, descriptive only.

## Secondary (reported whatever they show)

1. Within-task concordance: share of (resolved, unresolved) pairs of the same task where the
   resolved run's reviewed file scores higher after the patch (ties ½), with a bootstrap CI over
   tasks (2,000 resamples, seed 20261215).
2. **Against static metrics:** the same concordance for each Lizard/Pygments delta the authors
   publish (`cc_max_delta`, `cc_mean_delta`, `nloc_max_delta`, `dup_ratio_delta`; lower = better),
   and for "fewer lines after". Then the primary model plus all four deltas: likelihood-ratio test
   for the MergeGrade score (does it add information beyond the static metrics?).
3. Votes 0–3 instead of resolved: within-task concordance on votes.
4. By language: TypeScript/JavaScript (product path) vs the research-path languages; per
   category (modularity, API design, duplication, complexity).
5. Model mix: the primary model with model fixed effects added (are we only telling strong
   models from weak ones?).
6. Cost: number of scoring calls, wall time, and the engine's inputTokens summed; list cost at
   Workers AI prices on the day of the run.

## Limits stated in advance

The standard is three LLM judges, one of them a Claude model, with no human validation; the
MergeGrade judge is also an LLM. Agreement may partly reflect shared LLM taste. Only the reviewed
file is scored, though a patch may change more files. 11 of 13 languages go through the research
path, not the product's tuned prompts. Patches come from 14 models on the same 100 tasks: runs of
a task are not independent; stratifying by task handles the task, the model mix is checked in
secondary 5.

## Amendments

### Amendment 1 (2026-12-11 KST, before any patch was downloaded or scored)

The authors answered the request (2026-12-11 15:55 KST) and released the runs as a gated Hugging
Face dataset, PeiyangLiu/GoodCodeBench-Runs: `gate1_1269_runs.jsonl.gz` (all 1,269 Gate-1 runs
with metadata, start_sha, structured per-judge verdicts, static deltas and the candidate patch)
and `gate1_1258_patches.tar.gz`. Changes that follow, all fixed before seeing any patch:

- **Approval:** a judge approves when its `passed` field is true (not `decision == "pass"`; 60
  records say pass with quality 3, below the bar), as the authors instruct. Resolved = all three
  `passed`. Votes = number of `passed`.
- **Coverage:** the 11 ApsimX runs have no patch (licence), so 1,258 runs on 99 tasks.
- **No free-text rationales** (withheld by the authors to avoid leaking the hidden reference);
  per-judge booleans, quality (1–5) and confidence are present. Added secondary: concordance of
  the after score with each judge's own `passed` and quality score, one judge at a time (does the
  score agree more with one vendor's judge, including Claude Fable 5.2?).
- **Static baseline:** the Lizard deltas are used only where the run's `axis3.included` is true,
  as in the paper.
- **Licences:** patches carry their upstream licences (some GPL/AGPL). Patches, source files and
  per-run verdict files are not committed to the public repository; scores, analysis code and
  aggregate results are. The dataset's terms (no pre-training use, follow upstream licences) are
  accepted by the user on Hugging Face.
