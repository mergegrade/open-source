# V2c: does the score rise when developers really refactor? New repositories (preregistration)

Written 2026-12-13 KST, before any V2c repository was chosen, mined, labelled or scored. The user
chose this step on 2026-12-13 at 11:16 KST (decision card "개선하면 점수 오르나"), after V6e and the
size-correction test.

## Why

What the product shows on a pull request is a change: "+0.4 vs main". So far:
- V3 (Java experts) and V4 (real reviewer flags) show the score ranks files at one point in time.
- No experiment has shown that the change in score follows a real improvement.
- V2b came closest. Among labelled refactors the score rose in 72.1% of file changes, against
  55.7% among size-matched feature and fix changes. That is +16.4 points, but with 95% CI −1.7 to
  34.4 on 61 pairs: inconclusive.

V2c repeats V2b, unchanged where possible, on repositories none of our experiments has used, with
enough pairs to decide.

**Known before writing:** all of V2, V2b, V3, V4, V6–V6e, E1, E2, T1, T2, C, M and SIZE. In
particular V2b's effect size (+16.4 points) and its labeller (Aside, run by the user).

This study uses new commits only. GoodCodeBench is not used again.

## Repositories (fixed now)

GitHub search, run once and committed before mining:
- public, not a fork, not archived;
- primary language TypeScript, JavaScript or Python;
- ≥ 2,000 stars;
- pushed on or after 2026-11-01.

Leave out every repository used before:
- `validity-study/repos.txt` (M2, V2, V2b, V4);
- the repositories in `c3-sample*.csv` and `m-prs*.csv` (C and M);
- any repository whose name contains `awesome`, `tutorial`, `course`, `example`, `docs` or
  `interview`, since these hold few code changes.

Order the rest by a seeded shuffle (seed 20261221) → `v2c-repos.csv`.

## Mining (V2's rules unchanged)

`v2-mine.mjs` runs on each repository in that order. It takes first-parent commits of the default
branch from 2025-01-01 to 2026-12-12, from a shallow clone since 2024-12-15.

The rules are unchanged:
- **Eligible file change:**
  - a scored source path, not renamed;
  - 40–600 lines before;
  - after lines within ±20% of before;
  - lines changed ≥ 10% of before;
  - the commit changes ≤ 10 files;
  - ≤ 3 files per commit.
- **Refactor and control commits:** the same subject patterns as V2. Refactor commits change no test
  file.

**Stop mining** when the refactor candidates reach 2,000, or after 200 repositories, whichever comes
first. Candidates come in whole repositories: the repository that crosses 2,000 is mined to its
end. Each clone is deleted after mining.

Output: `v2c-candidates.csv`, committed before labelling.

## Labels (before any score)

**Labeller.** `claude -p` with Claude Opus 5.5, 20 items per call. Each item gets:
- the V2 audit question: "is this a change that keeps behaviour and aims at clearer or simpler
  code?";
- V2b's rules, word for word;
- the commit subject;
- the one file's diff (`-U2`, cut at 160 lines).

Answer Y or N. The labeller sees no score. It labels every refactor candidate.

**Labeller check, run first and committed with its result before labelling V2c.** The same
labeller re-labels V2b's 239 items (`v2b-items.csv`). Its agreement with V2b's labels
(`v2b-labels.csv`, Aside) must be ≥ 85%. If it is below, V2c stops with no verdict, and the user
decides whether to label with Aside instead.

**Spot check.** 40 V2c items, drawn with seed 20261221, 20 Y and 20 N, are written as an Aside
prompt file. The user may run it. If run, the agreement is reported, but it does not gate.

## Amendment 1 (2026-12-13 KST, after the labeller check failed, before any V2c candidate is mined)

The labeller check agreed 78.7% (188/239, below 85%; `v2c-check.md`, 4bba389). The user chose to
revise the labeller's wording and check it again on items it was not revised on. Nothing else in
this preregistration changes.

**Split.** V2b's 239 items are split with seed 20261222, within each Aside label (Y and N), into a
tuning half (120) and a test half (119). The split (`v2c-split.csv`: item, half) is committed before
any new wording is run.

**Tuning (tuning half only).** The question and V2b's rules may be reworded, for example to say what
does not count as a refactor (behaviour change, new feature, fix, dependency or config bump,
formatting only). At most 3 versions. For each version the tuning half's agreement and its
disagreements may be read. Test-half labels and test-half answers are not read before the wording is
frozen. Each version's prompt is committed with its tuning agreement.

**Freeze.** The chosen version's prompt is committed as the frozen labeller before it sees the test
half. The pick is the version with the highest tuning agreement (ties: the later version).

**Test (once).** The frozen labeller labels the test half once. It passes when agreement with
Aside on the test half is ≥ 85%. Cohen's kappa and, descriptively, agreement with V2's 40 audited
items are reported. The test half is not re-run and the wording is not changed after it.

- **pass:** the frozen labeller labels every V2c candidate, and V2c continues as preregistered.
- **below 85%:** V2c stops with no verdict. The user decides between Aside labelling and stopping.

Limit added: the labeller is tuned to agree with Aside, so it inherits Aside's reading of
"refactor".

## Amendment 2 (2026-12-13 KST, after Amendment 1's test failed, before any V2c candidate is mined)

Amendment 1's frozen labeller agreed 68.9% on the test half (a16ba96), so the Claude labeller is
not used. The user chose Aside labelling with fewer candidates. Everything not named here stays.

**Mining stop.** Mining stops when refactor candidates reach 600 (not 2,000), or after 200
repositories, whichever comes first. The repository that crosses 600 is mined to its end, and the
candidates are then cut to the first 600 in the seeded repository order and commit order.

**Labeller.** Aside, run by the user, with V2b's question and rules word for word (V2b's prompt
files are the template; not Amendment 1's wording). Each item shows the commit subject and the one
file's diff (`-U2`, cut at 160 lines), with no score.

**Batches.** The 600 candidates plus V2's 40 audited items (unmarked, for the check below) are
shuffled with seed 20261223 and written as 16 prompt files of 40
(`v2c-label-batch{01..16}-prompt.md`). The prompt files hold other projects' code and are not
committed; only `v2c-label-items.csv` (item, repository, commit, path, batch; no code) is committed
before the user runs any batch. The user's answers are saved without edits as `v2c-labels.csv`
(item, label).

**Labeller check.** On the 40 audited items, Aside's agreement with V2's independent audit must be
≥ 85% (as in V2b). If it is below, V2c stops with no verdict. The audited items stay out of the
primary analysis.

**Minimum size.** ≥ 130 matched pairs, unchanged. If 600 candidates give fewer, V2c stops with no
verdict and reports the count; it does not mine more.

The spot check in "Labels" is dropped: Aside is the labeller.

**Amendment 2a (2026-12-13 13:08 KST, before any batch is run).** At the user's instruction the 16
prompt files are run through the Aside CLI on the user's Mac instead of by hand: one call per file,
the file's text unchanged, each answer table saved raw (`~/Programming/v2c-data/aside/answers/`,
not committed) and parsed without edits into `v2c-labels.csv`. A batch whose table cannot be parsed
or misses items is re-run once whole; a second failure is reported and V2c waits. Nothing else changes.

## Sample

Refactor candidates labelled Y are matched to controls with V2's `pairs()`. Two rules change from
V2b, both fixed now:
- **Per repository:** ≤ 15 pairs, as in V2b.
- **Overall cap:** ≤ 400 pairs, up from 200, because the target is larger.

The rest is as before: seed 20261221, the nearest control of the same repository, without
replacement. Output: `v2c-pairs.csv`, committed before scoring.

**Minimum: 130 pairs.** That is about what +16 points needs for a CI lower bound above 0. With
fewer pairs, V2c reports descriptively, with no verdict.

**Split-outs.** For every pair, the M detector (`move-detect.mjs`, Amendment 1 rules) runs on the
commit. A file change whose code moved to a new file is flagged.
- The ±20% line rule already limits how much can move out.
- Flagged changes stay in the primary analysis.
- A sensitivity analysis leaves them out.

## Scoring

**Engine.** The production engine, run locally with `wrangler dev`:
- mergegrade-app `main` at `81171d0`;
- `/internal/score-file` with `noCache: true`, one request at a time;
- both sides of every file change.

The scoring path has not changed since V6. PR 93 changed only the fix prompt.

**Engine check, run first.** Rescore 30 V2b file versions (seed 20261221) and compare with
`v2b-scores.jsonl`, within 0.1 points. If 3 or more are off, stop.

Output: `v2c-scores.jsonl`. Δ = score after − score before.

**Cost cap:** US$5, including the engine check.

## Analysis (V2b's, unchanged)

`v2-analyze.mjs`, pointed at the V2c files.

**Primary:**
- share with Δ > 0 among refactors and among controls;
- the difference, with a 95% CI by bootstrap over refactor commits (2,000 resamples, seed 20261209).

**Verdict, as V2 and V2b:**
- **pass:** refactor share ≥ 65%, difference ≥ 15 points and the CI's lower bound > 0;
- **no effect:** the CI lies within ±5 points;
- **inconclusive:** anything else.

**Secondary (no verdict):**
- **Direction:** CI lower bound > 0, whatever the size. This is reported as "direction confirmed,
  below the preregistered size" when the difference is under 15 points.
- mean Δ and the commit-clustered OLS (as V2b);
- a language split;
- which criteria rise;
- the sensitivity without flagged split-outs;
- V2b and V2c pooled. This is descriptive, because V2b was seen.

Every result is reported whatever the verdict.

## What follows (fixed now)

- **pass, or direction confirmed:** the score change on a pull request can be described as
  following real refactors, with the measured size. V4's public write-up may add it.
- **no effect:** the PR comment should lead less with "vs main". The current score and the specific
  points come first. Any change to the comment is a separate, mock-up-first step.
- **inconclusive:** nothing changes, and the result is recorded.

## Limits

- The label is an LLM's reading of a diff and a subject, checked against another LLM tool's labels,
  not against the repositories' maintainers.
- Refactor commits are chosen by subject words, so they are the ones developers chose to call
  refactors.
- Controls change behaviour, so their score can move for reasons a refactor's cannot.
- The ±20% line rule keeps out large rewrites and splits, so V2c says nothing about them.
