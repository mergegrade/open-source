# AI slop check 1b (code a PR copied, index lookup with a convention skip): preregistration

Written 2026-12-17 KST. Plan: Doc "AI slop 검사 1b 사전 등록·검증 계획"
(https://claude.ai/artifact/MXqwZ51N9b944j8V7GiY9X). The user asked for it ("1,2 합친 걸 검사 1b로 사전등록하고
검증하기 위한 구체적인 계획을 세워보자") and chose "추천값으로 0단계 시작" on the decision card (2026-12-17 02:20 UTC):
codex on the Mac mini through Remote Control as the second labeller, first index build p95 ≤ 10 min as a pass
condition, and a stop if development precision is under 85%. Nothing here changes a score, a gate or a comment.

Check 1b is a new check, not a third revision of check 1. Check 1 ended "not shown" after its one allowed
revision (run 2, `slop2-results.md`: time p95 26.6 s at t100 and 26.5 s at t50 over the 25 s limit; Claude-only
precision 71% and 63%). Runs 1 and 2 are used below only as development data. The decision is made on run 3,
a fresh sample drawn after this file is committed.

## Question

Does check 1b flag blocks that a careful reviewer would ask the author to change, often enough (precision 90% or
more) and fast enough (p95 25 s per PR with the index cached) to be shown in PR comments?

## Detector (`mergegrade-analyzer`, branch `claude/project-thread-wsecnd`, commit `2a6d0d4`)

- `src/clone-index.mjs`: every source file of a base commit (analyzer `isSource`, not `isStandalone`) is cut into
  jscpd tokens (`@jscpd/tokenizer`, `mild` mode). JS family (`ts`, `tsx`, `js`, `jsx`, `mjs`, `cjs`) is one
  format (`tsx` grammar); Python and Java are separate, and families never share keys. Each window of k tokens is
  hashed; winnowing (window w, rightmost minimum) keeps the fingerprints. Index: fingerprint → (path, token
  position, start line, end line). Size limit: the analyzer's `MAX_FILE_BYTES` (512 KiB); no line limit.
- The index is kept per repository and updated from one base commit to the next: files in
  `git diff --name-only --no-renames` are removed and re-added.
- `src/new-clones-1b.mjs` `findCopies`: the PR's changed files are read at head and fingerprinted. Only windows in
  which at least 80% of the tokens are on added lines are looked up, in the base index without the paths the PR
  changed or deleted, and in a head index of the PR's own changed files. Hits on the same other file whose
  positions follow each other (gap ≤ w) join into one block; a block's size is its token span. Blocks under a
  threshold are dropped (`t100`: 100 tokens and 10 lines; `t50`: 50 tokens and 6 lines). The largest block wins
  where blocks overlap; a `within_pr` pair is shown once. Kind: `within_pr` when the other side is in the PR and
  at least 80% of its lines are added, else `existing`.
- Convention skip: for each block, count the files outside the PR (base index, paths the PR did not touch) whose
  fingerprints cover at least a share p of the block's token span. When that count reaches N, the block is
  recorded as `skipped_as_convention` and not shown. Files the PR adds are never counted, so a PR that pastes the
  same code into three new files is still shown.
- At most 5 blocks per PR are shown (largest first). The rest are counted.

## Step 0: development run on runs 1 and 2 (`node slop1b-dev.mjs prs 3`, `python3 slop1b_dev_choose.py`)

Done before run 3 is drawn; results below. Data: the 260 `ok` PRs of runs 1 and 2 (127 + 133), their 60 planted
copies (30 exact per run, rebuilt the same way), and every label from runs 1 and 2 (`slop1-review.csv`,
`slop1-labels-claude.csv`, `slop2-review.csv`, `slop2-labels-claude.csv`). A 1b block takes the label of an old
item it overlaps by half or more on the same path (preferring the same other path). Blocks shown under any
setting that no old label covers are labelled by Claude (Opus 5.5) with the same question, one representative per
cluster (same PR and path, overlapping by half), and marked as development labels
(`slop1b-dev-labels-claude.csv`).

Candidates: k ∈ {25, 50}, w ∈ {4, 8}, p ∈ {0.5, 0.7}, N ∈ {2, 3, 4}, for each set. For each setting: precision of
labelled shown blocks (at most 5 per PR), planted exact copies found and not skipped, and correct blocks
(`call` or `extract`) that the skip would hide, as a share of all correct blocks the setting finds before the
skip.

Choice rule, fixed before the table was computed, applied to each threshold set separately: keep settings with
planted recall ≥ 90% and skipped correct blocks ≤ 5%; of those, pick the highest precision; on a tie, the larger N
(the setting that hides less). A set whose best setting is under 85% development precision drops out; if both do,
step 0 stops: run 3 is not drawn and the result is reported.

Planted copies counted: all 30 exact copies of run 2 (planted in scope by Amendment 2), and those of run 1 whose
function reaches the set's minimum size (100 tokens and 10 lines for t100, 50 and 6 for t50, same tokenizer) and
whose origin and target are not standalone paths (`slop1b-planted-scope.mjs` → `slop1b-dev-planted-scope.csv`).
Run 1 planted any 8-40 line function from any source; 1b, like run 3, cannot find a smaller one or one under
`examples/`, `scripts/` and the like by design. This scoping was decided after seeing that run 1's misses were of
that kind, before precision was computed on the full data.

### Development results (2026-12-17, `slop1b-dev-results.md`, `.json`)

All 260 PRs ran (`ok` 260). Labels: 202 items of runs 1 and 2 plus 190 new development labels by Claude
(`slop1b-dev-labels-claude.csv`), so every shown block in the 5-per-PR reading of every setting is labelled.

**Step 0 stops. No setting reaches 85% development precision in either set, so run 3 is not drawn.**

| Set | Best setting | Precision | Planted exact found and shown | Skipped correct |
|---|---|---|---|---|
| t100 | k25 w4, p 0.5, N 2 | 78% (47/60) | 34/42 (81%) | 4 of 8 skipped |
| t50 | k25 w8, p 0.5, N 2 | 63% (91/144) | 39/47 (83%) | 7 of 38 skipped (10 unlabelled) |

- Precision moves little with k, w, p or N (t100 66-78%, t50 55-63%). The convention skip hides very few blocks
  (t100: 0 to 8 of about 150 shown), so it cannot lift precision much.
- Where t100 goes wrong (13 `no` of 60): 6 in one kkrpc PR that edits every transport adapter at once (the
  adapters' shared listener code is `within_pr`, so files outside the PR are not there to count as convention),
  5 in one iframe-resizer PR whose duplicates are generated bundles under `js-dist/` (not excluded by `isSource`),
  1 in ccproxy and 1 in FastGPT. Two PRs carry 11 of 13 errors; the precision estimate rests on about 18 PRs.
- At t50 the wrong items spread wider: per-model ML code (orb-models, mlx-audio), sibling schematic factories
  (nestjs) and plugin scripts (ArchiveBox), all edited by the PR itself, plus the same two PRs.
- Speed is no longer the problem. Lookup per PR (fetch of the changed files at head + lookup with skip, one set):
  p50 0.38 s, p95 1.9 s. First build (fetch + tokenize, four indexes at once): p50 0.9 s, p95 6.5 s, max 221 s
  (FastGPT, 1,295 files). Index size p50 0.9 MB, p95 8.2 MB (k25 w4). Updates between the sampled bases were slow
  (p50 8 s, p95 131 s) because those bases are often months apart and the blobless clone fetched each changed
  file; the 7-day update of run 3 was not measured.
- Claude's labels apply the same idea as the skip (sibling adapter and plugin code is `no`), so a human or outside
  labeller would be needed before any of this counts as a result; the stop does not depend on that.

## Run 3: sample

- Source and eligibility as in check 1 (`slop1_candidates.py`, AIDev). Seed 20261218. The 100 repositories of
  `slop1-sample.csv` and `slop2-sample.csv` are left out. 30 `js` and 20 `py` repositories; per repository 1
  merged agent PR, 1 closed-unmerged agent PR, 2 human PRs → 200 PRs. Fork point as in check 1 Amendment 1.
- Planted copies: 30 human `ok` PRs in seeded order. One function of 10 to 40 lines and at least 100 tokens is
  copied from a source the PR did not change into the PR's first changed source, as added lines, exactly and with
  the function and parameter names renamed. The origin must not be convention code: its fingerprints may be
  shared (p of the function's span) with at most 2 other files of the base. Exact recall is part of the decision;
  renamed is reported.
- Review items: at most 5 shown blocks per PR, at most 150 in all, in seeded order. In addition, 30 blocks drawn at
  random from those skipped as convention are read with them; the labellers are not told which is which.
- If a set has fewer than 40 labelled items, 100 more PRs are drawn once in the same seeded order.

## Run 3: time

The product builds the index once at install and updates it on each push to the default branch. Run 3 copies that.

- Per PR: index update from the default-branch commit 7 days before the fork point to the fork point, fetch of the
  PR's changed files at head, and the lookup with the skip. The index is taken as cached.
- First build per repository (fetch included) and index size (fingerprints × 24 bytes) are measured. A PR that
  comes before the first build finishes would be shown "analysis not ready" in the product.

## Labels

- Question as in check 1: would a careful reviewer of this repository ask the author to change this, by calling
  the existing code (`call`) or by extracting one shared function or constant (`extract`)? Or is the repetition
  fine (`no`)? `call` and `extract` are correct.
- First labeller: Claude (this thread), blind to set, group and skip status; committed before the second runs.
- Second labeller: `codex` CLI on the user's Mac mini (`gpt-5.6-terra`, effort medium) through Remote Control,
  with `slop1_label_model.py codex`. Only excerpts of the public AIDev repositories are sent. If OpenAI API credit
  returns, `gpt-6.2-sol` may be used instead.
- The user reads every disagreement and 20 agreed items (seeded). Final label: the user's where read, else the
  agreed label. If more than 3 of the 20 agreed items differ from the user, the user reads all agreed items or the
  result is reported as provisional.
- If no second labeller can run: Claude's labels plus the user's reading of 30 seeded items, verdict provisional.
  A provisional pass does not go into the product.

## Decision rule (run 3)

| Measure | Pass |
|---|---|
| Precision (final labels) | ≥ 90%, at least 40 labelled items |
| Planted exact copies found and shown | ≥ 80% |
| Time per PR, p95 (that set) | ≤ 25 s |
| First index build per repository, p95 | ≤ 10 min |
| PRs cut by a file limit | ≤ 10% |
| Correct blocks among the 30 skipped | report only (count and Wilson interval) |
| Index size | report only (median and p95 per repository) |

A set passes when it meets the first five rows. If both pass, the set with more correct items is chosen. If none
passes, check 1b is not shown; one revision is allowed, on a fresh sample, preregistered as an amendment. Flag
rates of agent and human PRs are reported; if agent PRs are not clearly more often flagged, the wording is
neutral.

## Run

```
node slop1b-dev.mjs prs 3                 # step 0
python3 slop1b_dev_choose.py tolabel
python3 slop1b_dev_choose.py choose
node slop1b-planted-scope.mjs             # run 1 planted copies in scope
# step 0 stopped (development precision under 85%); run 3 was not drawn
```
