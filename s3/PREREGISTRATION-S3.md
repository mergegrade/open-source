# Preregistration: S3 stage 1 (MergeGrade's signals against maintainers' own merge decisions)

Written 2026-12-17 about 10:16 KST, before any S3 sample is drawn, before any pull request of the
sample is fetched or graded, and before any of the candidate checks exists. Approved by the project
owner on 2026-12-17 10:07 KST (the option "1단계 A와 B 진행" on the design "외부 자료로 본 MergeGrade
보완점과 S3 실험 설계": about two days, stop at US$30). Stage 2 (C in the design, an agent
experiment) is not part of this document and needs its own preregistration and approval.

Known when this was written:

- Every reading so far that favoured MergeGrade was made by AI readers (S1, S2, V2c, H25). No
  result compares a MergeGrade number with a decision a maintainer made.
- S2 (`../policy-docs/results-s2.md`, `results-s2-posthoc.md`): a cleanup that raised the score
  more was not the one readers preferred (13 to 17), and the benefit of cleaning did not depend on
  the files' starting score.
- GoodCodeBench (V6, T1): static checks on a patch alone did not separate approved patches (48.7%);
  MergeGrade's score agreed with the judges in 61.2% of within-task pairs, inconclusive.
- Slop check 1 (`claude/project-thread-wsecnd`, `slop-checks/slop1-results.md`): the check for
  code a PR rebuilds failed its validation (9 to 12 of 30 planted copies found, precision 32 to
  43%); agent PRs that were merged were flagged more often than closed ones (24% against 12%).
- Sources of 2026-12-17 (Go's contribution policy, Google DeepMind's guidelines for agent
  contributions, GoodCodeBench's categories): maintainers name unfinished scope, rebuilt code and
  mixed, oversized patches as what they turn down. None of them shows numbers on real decisions.

## Questions

A. Among agent-written pull requests of the same repository, does a MergeGrade signal, or one of
   the candidate checks, point at the one the maintainers merged rather than the one they closed?
   And does it do so beyond what the size of the change already says?
B. Do the candidate checks find what they claim to find (planted cases, and a reading of what they
   flag)?

One primary signal: the **PR score**. Everything else is reported by the same rule and named
"beside" (other product signals, baselines) or "candidate" (the new checks).

## Deviation from the design, stated before anything is run

The design lists three candidate checks. The "rebuilt code" check is **left out of S3**: its
repair and re-validation belong to the thread that owns slop check 1, the present detector failed
its validation, and it takes up to minutes per PR (95th percentile 180 seconds). The sample list is committed, so that
thread, or an amendment here, can add the signal to the same PRs later. S3 runs two candidate
checks: unfinished change and mixed purpose.

## The sample

**Source.** AIDev (`hao-li/AIDev` on Hugging Face), tables `pull_request` and `repository`, through
`slop1_candidates.py` of `claude/project-thread-wsecnd` unchanged: closed agent PRs of repositories
whose language is TypeScript, JavaScript or Python, that are not forks, have 100 stars or more, and
have at least one merged and one closed-unmerged agent PR (4,092 repositories, 142,308 PRs; the
list's sha256 starts `74d66bec1b2d458f`, and the Mac checks it before drawing).

**Left out before drawing.** The repositories of `slop1-sample.csv` and `slop2-sample.csv` (seen
while slop check 1 was built), the organisations `mergegrade` and `anthropics`, and repositories
with fewer than 2 merged or fewer than 2 closed-unmerged PRs in the list.

**Drawing.** `random.Random(20261217)`. Within each group (js: TypeScript and JavaScript; py:
Python) the repository names, sorted, are shuffled once. The Mac walks each shuffled list. For a
repository it shuffles the merged PR numbers (sorted first) and the closed-unmerged ones the same
way, each with `random.Random(f"20261217:{repo}:{merged}")`, and screens them in that order until 2
of each pass the screen or 6 of a kind have been tried; a repository that does not reach 2 and 2 is
skipped. The walk stops at **90 js and 60 py repositories** (600 PRs). In each group the first
third to qualify (30 js, 20 py) are **dev** repositories and the rest (60 js, 40 py) are **test**
repositories. `s3-sample.csv` (the 600 PRs with their role) and `s3-screen.csv` (every PR screened,
with the first rule it failed or `kept`) are committed before anything is graded.

**The screen** (GitHub's API, in this order; the first failure is recorded):

1. `gone`: the PR or repository cannot be read, or its merged state differs from AIDev's.
2. `quick_close`: closed without merging less than 1 hour after it was opened.
3. `bot_close`: closed without merging by a bot account (type `Bot`, or a login ending `[bot]`).
4. `duplicate`: closed without merging, and its title, body or a conversation comment matches,
   ignoring case, `duplicate|supersed|replaced by|in favou?r of|closing in favou?r`.
5. `landed`: closed without merging, yet its last commit is in the default branch's history.
6. `files`: the PR's file list has no file the analyzer scores, or more than 25 of them (the
   product's limit per PR), or more than 250 commits.

Rules 2 to 5 apply to closed-unmerged PRs only: they remove closings that are not a decision
about the change. A change that was squashed into the default branch by hand after its PR was
closed is not found by rule 5; that stays as noise against every signal alike.

## What is graded: the PR as first opened for review

Review changes a merged PR, so its final state would flatter every signal. For each PR:

- `first_feedback_at`: the earliest review, review comment or conversation comment by an account
  that is neither a bot nor the PR's author.
- `before_feedback`: the graded commit is the PR's last commit whose committer date is at or before
  `first_feedback_at`.
- `no_feedback`: nobody else wrote; the graded commit is the PR's last commit.
- `first_source_commit`: no commit precedes the feedback, or the commit chosen changes no file the
  analyzer scores (an agent's empty plan commit, a rebased branch): the graded commit is the
  earliest commit of the PR at which it changes one.

The base is the merge base of the graded commit and the PR's base commit. `head_rule`,
`review_commits` (commits of the PR after the graded one) and both shas go into `s3-prs.csv`. After
grading, a PR whose graded diff has no scoreable file or more than 25 gets status
`excluded_files`; it is not replaced. The verdicts use all graded PRs; a table beside repeats the
primary signal without the `first_source_commit` rows.

## Signals

"Favours" says which side of a pair the signal points at as the one to merge.

| signal | what it is | favours |
|---|---|---|
| `lines` (baseline) | added plus deleted lines of the graded diff, all text files | fewer |
| `files` (baseline) | changed files | fewer |
| `tests` (baseline) | 1 when the diff touches a test file (the analyzer's test-path rule) | 1 |
| **`score`** (product, primary) | the PR score: `prScore` of mergegrade-app `81171d0` over the files' scores | higher |
| `gate` (product) | 1 when `evaluateGate` of that commit passes with the default `.quality.yml` | 1 |
| `min_delta` (product) | the lowest head-minus-base score among changed files that exist on both sides; empty when there is none | higher |
| `size_warning` (product) | 1 when `isTooBig(measureSize(…))` of that commit warns | 0 |
| `unfinished` (candidate) | number of findings of rules U1 and U2 | fewer |
| `mixed` (candidate) | 1 when rule M fires | 0 |

**Scoring.** The set-up pinned for S1 and S2, used and never changed: mergegrade-app `81171d0`,
mergegrade-analyzer `7b5ffd1`, the local engine on the Mac mini, research score, `noCache`. Each
scoreable changed file is scored at the graded commit, and at the base when it exists there, on
its own; moved-code groups (D-131) are not formed. The functions named above are called from the
pinned work tree, not re-implemented, and `s3-setup.json` records their paths and the versions
before the first dev repository is graded. If the pinned tree lacks one of them, that signal is
dropped and the report says so. 10 minutes per PR; beyond that the status is `timeout`.

**The candidate checks** are written for S3 as stand-alone scripts (`s3-checks.mjs` and what it
imports), attached to nothing in the product. They see the repository at the graded commit and the
graded diff.

- U1, old function still used: the PR adds a function, class or exported constant Y; in at least
  one file it touches, a use or import of an existing X is replaced by Y; and at the graded commit
  at least one file the PR does not touch still imports or calls X. One finding per X.
- U2, new export nobody uses: the PR adds an exported name (a public top-level name in Python:
  no leading underscore, or listed in `__all__`) that nothing else in the repository at the graded
  commit refers to. One finding per name. Test files, files named as package entry points, and
  names a framework finds by convention are not findings; the list of conventions is part of the
  frozen script.
- M, mixed purpose: the PR has at least one scoreable file whose change alters behaviour, and at
  least 2 other scoreable files, making up at least 20% of its changed scoreable files, whose
  change is only layout, comments, import order or renames by the same token-level comparison.

These definitions are the starting point. The Mac may sharpen them **on the dev repositories
only** (thresholds, what counts as a use, the convention list). Then the scripts are committed with
their sha256 in `s3-setup.json` (the **freeze**). No PR of a test repository is fetched, graded or
checked before the freeze commit, and the scripts do not change after it. The cloud checks the
commit order before analysing.

## A: the comparison and its verdicts

A pair is one merged and one closed-unmerged PR of the same repository, both graded (up to 4 pairs
a repository, about 400 in the test repositories). In a pair a signal agrees (it favours the
merged PR), is against, or ties; a pair where either PR lacks the signal's value is left out for
that signal.

- **Decided share**: agree / (agree + against).
- **All-pairs share**: (agree + half the ties) / pairs.
- **Size-matched pairs**: pairs whose `lines` are within a factor of 2 of each other.
- **Intervals**: 95% percentile intervals over 5,000 resamples of the repositories, seed 20261217.

Verdict of a signal, on the **test repositories only** (`s3_analyze.py`, committed with this
document):

| verdict | rule |
|---|---|
| no verdict | fewer than 100 decided pairs (graded signals) or 40 (flags and counts: `tests`, `gate`, `size_warning`, `unfinished`, `mixed`) |
| not shown | decided share under 60%, or its interval's lower bound at or under 50% |
| separates beyond size | decided share 60% or more with the lower bound above 50%, and: for a graded signal, its all-pairs share minus that of `lines` over the same pairs has a lower bound above 0; for a flag or count, its decided share among size-matched pairs is 55% or more (20 or more decided size-matched pairs) |
| separates, not beyond size | the first two hold and the size condition does not |
| separates, size control not readable | a flag or count with fewer than 20 decided size-matched pairs |

`lines` itself gets "separates" or "not shown". The design's "higher than the changed-lines
baseline with the difference's lower bound above 0" is this rule for graded signals; for flags it
is read as holding among size-matched pairs, because a flag ties in most pairs and its all-pairs
share cannot be set against a graded one. The 60% and 50% bars and the 100-pair floor are the
design's.

No correction for the number of signals: one primary verdict (`score`); the others are leads.

**Beside, no verdict:** the primary signal without `first_source_commit` rows; by agent; how many
merged PRs have commits after the graded one; every signal on the dev repositories.

## B: the candidate checks themselves

**Planted cases (unfinished change, rule U1).** After the freeze, from repositories of the
candidate list outside the 150 and outside the slop samples (seeded walk as above, at most 3 cases
a repository, half js and half py), by a script that uses plain text search and not the checks'
own code: pick an exported function with importers in at least 3 files; make the change "add a
renamed copy and switch the importers to it".
- 30 **positive** cases: every importer switched but one. The check must report the old function.
- 30 **negative** cases: every importer switched and the old function deleted. No finding expected.
- Pass: at least 80% of the positives found (24 of 30) and at most 10% of the negatives flagged
  (3 of 30), with at least 25 cases of each kind that ran.

**Reading of flagged items.** From the findings on test-repository PRs, a seeded draw
(`random.Random(20261217)`) of 30 items of the unfinished-change check (15 of U1 and 15 of U2; when
one rule has fewer, all of them and the rest from the other) and 30 of rule M; if fewer exist, all
of them. Each item is read once by two readers with `s3-item-prompt.md`: Claude Opus through the
Aside CLI (`claude-opus-5-5`) and codex with its default model, each in a new session without
tools. An item is **real** when both answer `yes`.
- Pass: real in at least 80% of the items both readers answered, with at least 10 such items;
  fewer is "no verdict".

A check **passes B** when its reading passes and, for unfinished change, the planted cases pass
too. Rule M has no planted set: a planted formatting change would only test the token comparison.

**GoodCodeBench, descriptive.** The frozen checks are run on the TypeScript and JavaScript patches
already at `~/Programming/goodcodebench-data` (7 tasks, about 90 patches; nothing is downloaded).
Flag rates of approved and unapproved patches are reported; no verdict.

## What follows from each result (written before the data)

| result | what is done |
|---|---|
| `score` separates beyond size | "Triage before review" has support in this sample. Any public use is the owner's decision. |
| another product signal separates beyond size and `score` does not | No claim from the score. The other signal is a lead to confirm on a new sample. |
| only `lines`, `files`, or product signals "not beyond size" | Do not say the score triages pull requests. Lead the first screen with size and scope; keep the score for choosing what to clean. |
| a candidate check separates beyond size and passes B | A mock-up first, then build that check, then stage C on it. |
| a candidate check misses A or B | It is not built. |
| nothing separates, `lines` included | The outcome is redesigned (reviewers' maintainability comments, as in V4) before any further claim; human reading comes first. |

## Stops

- US$30 of model cost in all (scoring and reading). The Mac reports the spend after the dev
  repositories; if the cost per PR there puts 600 PRs above US$30, it stops before the test
  repositories and reports.
- The 4 GB disk guard as before; clones are blobless, one repository at a time, removed when the
  repository's PRs are done.
- One heavy process at a time on the Mac. No installs without the owner's word. No call to
  production. No write to any outside repository; no comment, issue or message anywhere.
- GitHub's API limits: the collector waits for the reset, it does not use another token.

## What is committed

Ids, numbers and verdicts only: `s3-sample.csv`, `s3-screen.csv`, `s3-prs.csv` (repo, pr, role,
merged, agent, head and base sha, `head_rule`, `review_commits`, every signal, status, cost,
seconds), `s3-items.csv` (item, repo, pr, rule, path, line, `drawn`; no code and no symbol text),
`s3-planted.csv` (case, repo, sha, kind, flagged, status), `s3-read-aside.csv` and
`s3-read-codex.csv` (item, answer), `s3-gcb.csv` (task, patch id, approved, findings),
`s3-setup.json`, the scripts. Never committed: source or diffs of outside repositories, PR titles,
bodies or comments, filled prompts, readers' raw answers, GoodCodeBench patches.

## Who does what

- Cloud: this document, `s3_analyze.py` and `test_s3.py`, `s3-item-prompt.md`, the check of the
  commit order, the analysis, the reading note, the documents.
- Mac mini: the candidate list's hash, the drawing and the screen, the collection, the scoring
  runner, the candidate checks (dev repositories, then the freeze), the test repositories, the
  planted cases, the readings, the GoodCodeBench run. It pushes data files to
  `claude/project-thread-slp3yq` under `s3/` and reports after the sample, after the freeze, and
  at the end.

## Limits known in advance

- In many AIDev repositories the person who merges is the person who asked the agent. A merge is
  then "the requester accepted the result", not an independent maintainer's review. It is still a
  human decision on the change; the verdicts say nothing about which kind it was.
- A closed PR can be closed for reasons no signal can see (the idea was dropped, the issue was
  solved elsewhere). That lowers every signal's ceiling alike.
- Agent PRs of 100-star TS/JS/Python repositories in AIDev's window; nothing about human PRs.
- The graded commit is a reconstruction; force-pushed branches lose their first state.
- A signal that agrees with merging is not shown to be about maintainability by that alone.
- Readers in B are AI models again; B's reading says whether a flag is what it claims, not whether
  maintainers care.
