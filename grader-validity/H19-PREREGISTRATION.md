# H19: does a file's change history predict reviewer flags beyond the score? — preregistration

Registered 2026-12-14 (KST), before any commit history was collected for the V4 files. Plan:
`H-EXPERIMENTS-PLAN.md`, package W1. No engine request and no cost: V4's stored scores and labels
are reused unchanged, and history comes from `git log` on clones of the public repositories.

## Question

V4 found that files reviewers flag for maintainability score lower than clean files of the same
PR (OR 0.596 per 10 points, within-PR concordance 0.598). A static score sees one version of one
file. H19 asks whether how often the file has been changing (a "hotspot" signal) says something
the score does not: are files with more recent history flagged more, at the same score and size,
and does adding history rank the files of a PR better?

## Data

- **Files and outcome:** exactly V4's analysis table (`v4_analyze.file_table` with
  `v4-labels-final.jsonl`): 745 files in 154 informative PRs of 26 repositories, flagged or clean
  as in V4. Scores, lines and changed lines are V4's stored values.
- **Base commit of a PR (`h19_collect.py`):** history must not include the PR's own commits. With
  `ref` the PR's reference commit (`v4-prs.csv`) and `D` the default branch:
  - `ref` is not an ancestor of `D` (squash or rebase merge): base = `merge-base(ref, D)`.
  - `ref` is an ancestor of `D` (merge commit): `M` = the oldest commit on `D`'s first-parent line
    that contains `ref`; base = `merge-base(ref, M^1)`.
  - `ref` lies on `D`'s first-parent line itself (fast-forward): the PR's commits cannot be
    separated; the PR is dropped and counted.
- **History of a file:** non-merge commits reachable from the base that touch the file's path, with
  committer time `t` in `(t_base − W days, t_base]`, where `t_base` is the base's committer time.
  Renames are not followed. Nothing at or after the PR is used.
  - `commits_W`: number of such commits. `authors_W`: distinct author emails among them (lower-cased;
    counted only, never written to a file). `churn_W`: lines added plus deleted to the path in them.
  - `W` = 180 is primary; 90 and 365 are sensitivity.
  - `new` = 1 for a file the PR adds (V4 status `added`); its history is whatever git finds, normally 0.
- **Clones:** the default branch of each repository with full blobs, deep enough that every window
  is covered (the collector deepens a clone until `t_base − 366 days` is inside it for every PR, and
  fails otherwise). Clones are not committed.

## Analysis (`h19_analyze.py`)

Conditional logistic regression with the PR as stratum, as in V4.

- **Reduced model:** flagged ~ score/10 + log(lines) + log(1 + changed) + new.
- **Full model:** reduced + log(1 + commits_180).

**Primary, both must hold for "pass":**

1. Likelihood-ratio test of the full against the reduced model (1 df): p < .01, and the history
   coefficient is positive (more history, more flags).
2. Leave-one-PR-out: each PR's files are ranked by the linear predictor of a model fitted on all
   other PRs. Within-PR concordance = share of (flagged, clean) pairs of the same PR where the
   flagged file has the higher predicted risk (ties 1/2), pooled over PRs. The full model's
   concordance minus the reduced model's, paired bootstrap over PRs (2,000 resamples, seed
   20261214, percentile 95% CI): lower bound > 0.

**Verdict:**

- **pass**: 1 and 2 hold.
- **association only**: 1 holds, 2 does not (history relates to flags but does not rank better
  out of sample).
- **opposite**: LR p < .01 with a negative coefficient.
- **not supported**: otherwise.
- **no verdict**: fewer than 100 informative PRs remain after dropped PRs.

**Secondary, no verdict:**

- The full model's leave-one-PR-out concordance against the raw score's (V4's 0.598) and against
  `−log(1 + commits_180)` alone.
- `authors_180` and `churn_180` (each as log(1 + x)) in place of `commits_180`.
- Windows of 90 and 365 days.
- A hotspot flag in place of the history term: `commits_180` above, and score below, the median of
  the repository's analysed files.
- Without the size terms; JS/TS and Python separately (as in V4, at least 20 informative PRs).
- Excluding files the PR adds; excluding modified files that do not exist at the base; excluding
  PRs whose base is more than 60 days older than the PR's first review comment (a sign the PR
  targeted another branch, which undercounts history).
- The score's odds ratio in the reduced and in the full model (does history take over part of
  what the score explains?).
- Spearman correlation of `commits_180` with score, lines and changed lines.

## Limits stated in advance

Reviewers comment where the PR changes code, and files that change often are also the files PRs
change most; the changed-lines term and the within-PR design address this only in part. A PR that
targeted a branch other than the default gets an older base and less history. Renamed files look
younger than they are. V4's flags are a noisy signal of maintainability, and 154 PRs give a wide
interval for a difference in concordance: a small real gain can come out as "association only".

Every result is reported whatever the verdict.
