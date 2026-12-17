# AI slop check 1c (maintainer comments as the answer key): preregistration

Written 2026-12-17 KST, before any check is run on these PRs. Plan: Doc "AI slop 검사 1c: 메인테이너 지적을
정답으로 쓰는 검증 계획" (https://claude.ai/artifact/BqTS9BQyW28y6gLWBHXobv). The user asked for it ("1번 부터
먼저 진행하고, 2번으로 질문을 좁히고, 3번을 보조신호로 같이 기록해보자") and chose "추천값으로 시작" on the
decision card (2026-12-17 05:13 UTC): inline review comments only, codex on the Mac mini as the second labeller,
the thresholds below. Nothing here changes a score, a gate or a comment.

## Why

Checks 1 and 1b measured "is this code elsewhere too" and used one labeller (Claude) as the answer key. Both
stopped (check 1: not shown twice; 1b step 0: development precision 78% under 85%). Most wrong flags were code
that is similar by design (sibling adapters) or by build (a `js-dist` bundle). Here the answer key comes from
the people whose judgement the check is meant to anticipate: maintainers who told an agent PR that it
duplicated code.

## Question

Does a clone check flag, ahead of the maintainer, the place where a maintainer later asked an agent PR to
reuse existing code, while staying quiet on agent PRs that people reviewed without such a remark?

## Data (AIDev, Hugging Face `hao-li/AIDev`)

`slop1c_candidates.py` (run once, outputs committed except the reading material):

- Population: AIDev `pull_request` agent PRs in repositories whose language is TypeScript, JavaScript, Python
  or Java with 100+ stars (189,329 PRs).
- Human comments: `pr_review_comments` (inline: path, diff hunk, commit) whose author is not a Bot account,
  not the PR author and not an agent account (name matches `[bot]`, copilot, codex, claude, devin, cursor,
  jules).
- Candidates: the first comment of a thread (`in_reply_to_id` empty) matching the phrase list in the script
  (already exists/have/implemented…, duplicat, reuse, existing helper/util/function…, use the existing,
  copy-paste, DRY). 664 comments, 520 PRs, 298 repositories.
- Negative pool: agent PRs with 3+ such human inline comments and no matching comment anywhere: 3,631 PRs.
- Split: repositories into development (40%) and evaluation (60%) by `sha256("20261219:" + repo) % 100 < 40`.
  Evaluation has 324 candidate PRs, development 196. Verdicts use evaluation only. Development is for step 2
  (check C) and is not used to tune checks A and B, which are frozen.

## Labels

Two labellers read each candidate's repository, path, comment body and the last 12 lines of its diff hunk
(`slop1c-items.jsonl`, kept out of git because hunks hold code). No check output is shown to them. Each
returns one class and a bot flag:

| class | meaning |
| --- | --- |
| existing | the maintainer says the PR re-creates code, a type or a function that already exists in the repository (and should use or move it) |
| within_pr | the maintainer says the PR repeats the same code more than once inside its own changes |
| library | the maintainer says to use an external library or package instead |
| other | not a remark about duplicated code (a duplicated test, doc text, data or config entry; a duplicate check in the logic; the phrase only appears in passing; an answer to the agent) |

`bot` = the comment is plainly an automated review tool posting from a user account (a tool name, severity
badge, "Agent:" header). Bot comments are excluded from positives.

- Labeller 1: Claude (this session), `slop1c-labels-claude.csv`.
- Labeller 2: codex `gpt-5.6-terra` on the Mac mini (`codex exec --ephemeral --sandbox read-only`, empty
  folder), same instructions, `slop1c-labels-codex.csv`.
- A class counts only where both agree. Disagreements go to the user, whose choice is final; until then they
  are left out.

## Positives and negatives

- Positive PR: at least one agreed `existing` or `within_pr` comment that is not a bot. Primary target:
  `existing`. A PR with both counts under `existing`.
- Location: the comment's `path`, its commented line (new-file line of the hunk's last line) and its
  `original_commit_id`. Location metrics use only comments on a supported source file (ts, tsx, js, jsx, mjs,
  cjs, py, java) with a readable line; the rest are counted.
- Negatives: for each evaluation positive, 2 PRs from the negative pool, from the same repository when it has
  enough, else the same language within evaluation repositories; drawn without replacement with
  `random.Random(20261220)` over the pool sorted by key, positives in comment-id order.

## Checks (step 1)

Each PR is checked out at the commented commit (`original_commit_id`; for negatives, the PR's last commit) and
compared with the base the PR forked from (merge-base with the default branch at that time, as in check 1
amendment 1).

- A: check 1b as frozen after step 0 (analyzer `2a6d0d4`, `src/new-clones-1b.mjs`, k 25, w 4, share 0.5,
  minFiles 2).
- B: check 1 amendment 2 (analyzer `0a67900`, `src/new-clones.mjs`, jscpd per PR).

Both at t100 (100 tokens, 10 lines) and t50 (50 tokens, 6 lines).

## Measures (evaluation split)

- Location recall (primary): share of `existing` positives (with a location) where the check flags a block in
  the commented path whose lines come within 10 of the commented line.
- PR recall: share of positive PRs where the check flags anything.
- Negative flag rate (primary): share of negative PRs where the check flags anything.
- Lift: PR recall ÷ negative flag rate.
- Reported only: `within_pr` location recall, `library` count, implied precision at the observed base rate
  (520 of 9,283 reviewed agent PRs had a candidate comment).
- Auxiliary signal (step 3, recorded, no verdict): for each flagged block, the share of commits in the 12
  months before the base that touched one file of the clone pair and also touched the other.

Intervals: Wilson 95%.

## Verdicts (per check and threshold)

| verdict | condition |
| --- | --- |
| shown | location recall ≥ 30% with lower bound ≥ 20%, and negative flag rate ≤ 5% with upper bound ≤ 8%, and lift ≥ 5 |
| not shown | any of the above missed |
| no verdict | fewer than 60 evaluation `existing` positives with a location, or fewer than 120 negatives |

## Stops

- Fewer than 100 agreed `existing` positives over both splits after labelling: stop before running checks and
  report; ask the user whether to add general PR comments (`pr_comments`) as PR-level positives.
- Class agreement between the labellers under 70%: stop and report (the classes are not clear enough).
- More than 30% of positives whose commented commit or base cannot be fetched: stop and report.

## Planned actions

- A and B not shown: text similarity alone does not anticipate maintainers; go to step 2 (check C: a new
  function equal to an exported function of the repository), built on development, preregistered separately.
- A or B shown: mock-up for that check first, as for every UI change.
