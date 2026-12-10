# V4: do files that reviewers flag for maintainability score lower? — preregistration

Registered 2026-12-10 (KST), before any pull request was mined, any comment labelled or any file
scored. Plan: Doc "유지보수성 채점기 성능 입증: 추가 실험 계획" (V4). V3 compared the score with
research ratings of Java code; V4 uses judgements made in real reviews, on the product's own
languages (TS/JS/Python).

## Data (`v4-mine.mjs`)

- **Repositories:** the 28 public repositories of V2 (`v4-repos.txt`).
- **PRs:** merged between 2025-06-01 and 2026-11-30 (UTC), opened by a human, read newest first
  (`sort=updated`), at most 40 per repository that meet all of:
  1. at least one inline review comment by a human other than the PR author (bots: GitHub `Bot`
     accounts and known bot logins);
  2. at most 30 changed files, and at least 2 scored source files (MergeGrade's path rule, as in
     V2) with status modified or added.
- **Reference commit:** the commit the earliest human inline comment was made on
  (`original_commit_id`). Every eligible file of the PR is scored as it was at that commit, the
  version the reviewers read. Files absent at that commit are dropped and counted.

## Labels (`v4-classify.mjs`, `v4-audit.mjs`)

- Each **top-level** human inline comment (replies are not labelled) is labelled by Claude Code
  (`claude-opus-5-5`, 20 comments per run, no tools) as **M** (asks for a change that makes the
  code easier to read, understand or change, without saying it is wrong) or **O** (anything
  else), with the definition in `v4-classify.mjs`. The model sees no score.
- **Check:** 40 labelled comments (20 M, 20 O, seed 20261210) are labelled again, blind, by an
  independent reviewer (Aside, run by the user) with the same definition. Agreement must be
  ≥ 85%. Below that, V4 stops with no verdict (lesson of E3/V2: weak labels make the result
  unusable).

## Groups

- **Flagged file:** at least one top-level human comment on it labelled M.
- **Clean file:** no human inline comment on it at all (M, O or reply).
- Files with only O comments are in neither group.
- Only PRs with at least one flagged and one clean scored file inform the comparison.

## Scoring (`v4-score.mjs`)

Production engine, `POST /internal/score-file`, `noCache: true`, one request at a time.

## Analysis (`v4_analyze.py`)

- **Primary:** conditional logistic regression with the PR as stratum: flagged ~ score/10 +
  log(lines) + log(1 + lines changed in the PR). The odds ratio per 10 points with a 95% CI.
- **Verdict:** **pass** if OR ≤ 0.80 and the upper bound < 1; **no effect** if the CI lies within
  0.90–1.11; otherwise **inconclusive**. Needs ≥ 100 informative PRs; fewer, no verdict.
- **Secondary, no verdict:** without size terms; the mean of the 8 LLM criteria instead of the
  total; within-PR concordance (flagged file scores lower than a clean file of the same PR);
  JS/TS and Python separately; the share of comments labelled M.

## Limits stated in advance

Reviewers comment on lines that changed, so a file with a larger change gets more comments; the
lines-changed term and the within-PR design address this only in part. A clean file may simply
not have been read closely. Comments are a noisy signal of maintainability.

Every result is reported whatever the verdict.

## Amendments

**Amendment 1 (2026-12-10 07:3x KST, during mining; no comment labelled, no file scored).** To
cut time and subscription use, the owner asked for a smaller sample and a cheaper labeller:
- **At most 25 PRs per repository** (was 40). Repositories already mined with the cap of 40 keep
  their first 25 PRs in the order they were kept (newest updated first), with their files and
  comments (`v4-trim.mjs`); the rest are mined with the new cap.
- **Labeller `claude-sonnet-5-5`** (was `claude-opus-5-5`), otherwise unchanged. The Aside check
  (≥ 85% on 40 comments) guards the cheaper model's labels as before.
- With fewer PRs the 100-informative-PR minimum may not be reached; it stays as registered.

**Audit result (2026-12-10 10:5x KST).** The user's blind Aside labels (`v4-audit-result.csv`)
agree with the Sonnet labels on 31 of 40 comments (77.5%), below 85%. Claude M kept 12/20,
Claude O kept 19/20: the labeller over-calls M. Under the rule above, V4 as registered stops with
no verdict, and so does the MI-1/MI-2 test on V4. No analysis (`v4_analyze.py`, `mi_v4.py`) has
been run.

**Amendment 2 (2026-12-10 10:5x KST, after the failed check, before any analysis; user decision).**
The check showed Sonnet O labels holding (19/20) and M labels over-called (12/20). One retry:
- **Relabel only the 1,076 Sonnet-M comments** with `claude-opus-5-5` and a stricter instruction
  (`v4-relabel.mjs`: same definition plus explicit O cases: design/API/config choices,
  performance/memory/CI, questions, tests, user-facing docs, bugs and risks, praise; "when in
  doubt, O"). Final label = O if Sonnet said O, else the Opus answer (`v4-labels-final.jsonl`).
- **New check** (`v4-audit2.mjs`): 20 final-M + 20 final-O, seed 20261213, excluding the 40
  comments already checked, blind Aside with the **original** definition (not the stricter
  instruction). ≥ 85% needed. Below that, V4 and the MI test on V4 stop with no verdict; no
  further retry.
- The analysis then reads the final labels (`V4_LABELS=v4-labels-final.jsonl`). Everything else
  is unchanged. Scores were collected before this amendment and do not depend on labels; files
  the engine rejected as too large (HTTP 413, recorded `too_large`) are dropped like `missing`
  and counted.
- Disclosed: this amendment was written after seeing the first check's disagreements (not any
  outcome); the stricter O cases came from the reasons the independent reviewer gave.

**Second check (2026-12-10 13:3x KST).** Blind Aside on 40 new comments agrees with the final
labels on 38/40 (95%; final M 20/20, final O 18/20), above 85% → analysis run with
`V4_LABELS=v4-labels-final.jsonl` (`results-v4.md`, `results-mi-v4.md`). Fix made at run time: the
MI criteria parser crashed on unscored rows (NaN instead of a dict); it now treats them as missing
(they are dropped anyway). No analysis choice changed.
