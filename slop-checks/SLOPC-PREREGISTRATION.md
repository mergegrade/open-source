# AI slop check C (a new function that does the job of one that already exists): preregistration

Written 2026-12-17 KST, before check C exists and before any of it runs on these PRs. Design: Doc "AI slop 검사 C:
의미가 같은 함수를 찾는 검사 설계" (https://claude.ai/artifact/3fDJRtfBw9yaLDsosNFXs8). The user asked for it ("그
방향으로 검사 C 설계를 해보자") and chose "추천값으로 0단계 시작" on the decision card (2026-12-17 11:15 UTC):

1. recall is judged on the comments that point at an existing function or method; all `existing` comments are
   reported only;
2. embeddings come from an open code embedding model run here (no code leaves the machine for them);
3. the pair judgement uses a small Claude model through the Anthropic API;
4. if step 0 finds too few function comments, the candidates are widened and labelled again (amendment).

Nothing here changes a score, a gate or a comment. This file follows check 1c (`SLOP1C-PREREGISTRATION.md`,
results `slop1c-results.md`, commit 4c78f8d) and reuses its answer key, split and negatives.

## Why

In 1c both clone checks were not shown against maintainer comments (location recall 5 to 15%, lift about 2).
Maintainers mostly say "a function that does this already exists", which text similarity does not see. Check C
asks whether the new code could have called something that exists.

## Step 0: what the maintainer comments point at

Input: the 147 comments both 1c labellers called `existing` and neither flagged as a bot (development 52,
evaluation 95; `slop1c-labels-agreed.csv`). Each is labelled with one kind:

| kind | meaning |
| --- | --- |
| function | an existing function, method or utility (including a method of an existing class or object) already does what the new code does, and the new code should call it, possibly with small changes |
| type | an existing definition should be reused rather than called: type, interface, enum, constant, data list, schema, annotation, mock or fixture, or a whole class declared again |
| extract | the new code repeats a block that exists elsewhere and the maintainer asks to move the shared part into a new common function or base |
| test | the duplication is in tests |
| other | none of these |

- Labeller 1: Claude (this session), `slopc-kinds-claude.csv`, committed before labeller 2's file is read.
- Labeller 2: codex `gpt-5.6-terra` on the Mac mini, `slopc_kind_codex.py` (same text as above, comment and
  diff-hunk tail only, empty folder, read-only), `slopc-kinds-codex.csv`.
- A kind counts only where both agree.
- Function positives (evaluation): agreed `function` comments that 1c could locate (source file, readable line,
  the commented commit fetched and run `ok` in `slop1c-run-targets.csv`).

Stop rules (checked by `slopc_kinds.py`, which prints the counts):

- Function positives in evaluation fewer than 30: stop, report, and widen the candidates by amendment (non-first
  comments of a thread and more phrases, labelled the same way) before building anything.
- Kind agreement between the two labellers under 70%: stop and report.

## Check C (built on development only)

For each PR: index the base commit, find the PR's new functions, gather candidates, ask a model.

- Index: every function and method in the base commit's source files (TS/JS via the TypeScript compiler API,
  Python `ast`, Java tree-sitter), skipping test, example, generated and vendored paths (the 1b list) and
  bodies under 3 lines. Per function: path, name, signature, whether it can be called from another file,
  called API names, code embedding. Cached by file content hash.
- New functions: functions of the head commit that overlap added lines and have no function of the same path
  and name in the base.
- Candidates: up to 5 per new function, from the k nearest embeddings and the top call-name overlap (Jaccard);
  the function itself and its own base version are excluded.
- Pair judgement: the model sees both functions (signature, body, path) and answers yes / partly / no to "can
  the new function's body, or most of it, be replaced by a call to the existing one", and on yes writes the
  call. A flag needs yes, a call that names the existing function, and an argument count the existing
  signature accepts.
- Run comparison (auxiliary, no verdict): when both functions are pure TS/JS or Python, run both on 20
  model-written inputs in a sandbox without network or file writes and record whether the outputs match.

Development choices, made on the development split only and frozen by an amendment that records the code hash
before evaluation runs: embedding model (candidates: jina-embeddings-v2-base-code; Qodo-Embed-1 if needed), k
(3, 5 or 10), the call-overlap cutoff, the prompt and the model. Development negatives: 2 per development
function-positive PR, drawn as in 1c from the 1c negative pool within development repositories with
`random.Random(20261222)`.

Development stop: if development location recall is under 30% or the development negative flag rate is over
10%, stop and report without running evaluation.

## Metrics and verdict (evaluation, run once after freezing)

Negatives: the 229 evaluation negatives 1c ran (`slop1c-targets.csv`, status ok). Same checkout rule as 1c.

- Location recall (primary): function positives where a flagged new function's line range comes within 10
  lines of the commented line in the commented file.
- Negative flag rate (primary): negatives with any flag.
- Lift: PR recall over the negative flag rate.
- Reported only: location recall over all 75 located `existing` comments (comparable with 1c A and B); whether
  the flagged existing function matches the one the maintainer named, where named; run-comparison agreement;
  implied precision at the 1c base rate; cost per PR.

| verdict | condition |
| --- | --- |
| shown | location recall at least 30% (95% Wilson lower bound at least 20%), negative flag rate at most 5% (upper bound at most 8%), lift at least 5, and time per PR after indexing p95 at most 30 s |
| not shown | any condition missed |
| no verdict | fewer than 30 located function positives or fewer than 120 negatives |

First-time index build time is reported (1b's 10-minute p95 is the reference).

Planned action: shown → a PR comment mockup first. Not shown but the run comparison agrees with most "yes"
judgements → look at the candidate step separately. Otherwise check C is not built.

## Cost ceiling

About 3 to 4 days and at most US$50 in model calls for steps 0 to evaluation.
