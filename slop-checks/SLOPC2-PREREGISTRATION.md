# Check C2: call-site reuse judgement (preregistration, 2026-12-17)

Plan doc: "AI slop 검사 C2: 호출 자리 단위로 재사용을 찾는 가설과 검증 계획" (Claude Docs). Follows check C
(SLOPC-PREREGISTRATION.md 75c0b56), which stopped at development (SLOPC-DEV-STOP.md 0066d15): its judge asked
whether the whole new function could be replaced by a call and sent "only a small part overlaps" and "the
existing function would need changes first" to "partly", while maintainers mostly ask to replace some lines and
the ground truth allowed small changes. The evaluation split of check C was never run or judged.

## Hypothesis

H-C2: with the judge question asked at call-site level (which lines of the new code could a call to the existing
function replace, and with what call), check C2 reaches, on the evaluation split, location recall >= 30% (95%
Wilson lower bound >= 20%), negative flag rate <= 5% (upper bound <= 8%), lift >= 5, and p95 time per PR after
indexing <= 30 s.

Premises, checked in order; a failed premise stops the work and is reported:

- P1 (shape of the ground truth): most maintainer function comments ask to replace some lines, or allow small
  adjustments, rather than replace a whole new function as it is.
- P2 (the judge can do it): shown the maintainer's function directly, the model names the right lines and call.
- P3 (the whole check): with candidate retrieval, H-C2 holds.

## What changes from check C, and what does not

Only the judge question, the answer format and the flag rule change (slopc2_judge.py, QUESTION there is the
registered text). Unchanged: index, embedding (jina int8, seq 128), candidates (embedding k 3/5/10 plus call-name
Jaccard top 3), units (new functions and added blocks, at most 30 each per PR), excluded paths (tests, .github,
generated, vendor), one call per pair, the Mac Claude Code command and isolation (slopc_judge.py CMD), the
targets (slopc-dev-targets.csv, slopc-eval-targets.csv) and the ground truth (agreed `function` comments of
slopc-kinds-agreed.csv, located as in slopc_analyze.py).

Flag rule (fixed): a pair flags its line range when all hold:

1. verdict yes;
2. the range [first, last] lies within the unit (every line of a unit is new code: a new function or an added block);
3. the call names the candidate and its top-level argument count is within the candidate's params_min..params_max;
4. the range does not already call the candidate;
5. fit is as_is or small (main rule). Comparison rule, computed from the same answers: fit as_is only.

Location: a flagged range hits a comment when it overlaps the comment line +-10 lines in the same file of the same
target. Location recall, PR recall, negative flag rate, lift, p95 time and implied precision as in slopc_analyze.py.

## Step 0': shape labels

Comments: the 59 agreed `function` comments (dev 20, eval 39). Two labellers, each blind to the other and to any
check output, see the repository, path, comment and hunk tail (slop1c-items.jsonl):

- Claude in the cloud session: slopc2-shape-claude.csv, committed before the codex labels are read.
- codex on the Mac: slopc2_shape_codex.py (gpt-5.6-terra, isolated as in step 0): slopc2-shape-codex.csv.

Labels: scope whole / lines / expression; fit as_is / small / change; named = the function name the comment gives,
or empty. Agreement on scope, fit and named reported separately (named agrees when both are empty or the same
name, case-insensitive).

Stop when scope agreement < 70%, or when P1 fails: among comments where both labellers agree on scope and fit,
fewer than 60% have scope lines/expression or fit small. Also stop when fewer than 20 comments agree on both.

The labels never change the ground truth: they only break results down. Labelling the evaluation comments makes
ground truth, not a look at the check.

## Step 1: judgement alone (development split only)

Gold pairs: each located dev function comment with an agreed non-empty named function, a unit in
slopc-run-dev-pairs.csv covering the comment line (+-10, smallest such unit) and a base function of that name in
the same repository at the base commit (found with slopc_functions.extract over the base tree; every function of
that name is paired). Correct = flagged under the main rule with a range hitting the comment line and the call
naming the gold function. Negatives: all 2,454 pairs of the 38 dev negative PRs, PR flagged when any of its
pairs with emb_rank <= 10 or an api_rank is flagged.

Models: claude-haiku-5-5 (main, as check C) and Sonnet (comparison), same command and isolation, same pairs.

Stop when, for a model, correct < 60% of gold pairs' comments or negative PR flag rate > 10% (more than 3 of 38).
If fewer than 8 gold comments exist, report and ask before going on. Step 2 uses haiku if haiku passes; if only
Sonnet passes, stop and ask (product cost); if neither passes, stop.

## Step 2: whole check on development

Judge the 1,869 pairs of the 19 dev positive PRs (negatives are done in step 1). Configurations: k 3/5/10 x API
candidates on/off x units function only / function+block x fit rule main/comparison = 24. Choice: the highest
location recall among configurations with negative rate <= 5% and p95 <= 30 s; if none, among those with negative
rate <= 10% and p95 <= 30 s; ties to the smaller k, then API off, then function only. Stop when every configuration
has location recall < 30% or negative flag rate > 10%.

The question wording may be revised at most twice during development. Each revision is committed with its reason
before it runs, and reruns step 1 and step 2 on all development pairs.

## Step 3: freeze and evaluate once

An amendment commit records the configuration, the sha256 of slopc2_judge.py, slopc_run.py and the analysis
script, and the model. Only then are the evaluation targets run (slopc_run.py RUN=eval) and judged, once.

| verdict | condition (evaluation split) |
|---|---|
| shown | all of H-C2's thresholds |
| not shown | any threshold missed |
| no verdict | fewer than 30 located function comments or fewer than 120 negatives |

With 31 located comments, the lower bound reaches 20% at 11 hits; with 229 negatives, the upper bound stays
<= 8% at 10 flagged PRs or fewer. Reported only: recall by shape label, name match where the comment names a
function, implied precision (base rate 520/9,283), targets not run.

## Cost

Judging runs on the Mac with its Claude Code login (no API key); stop and ask if its usage limit is reached.
Indexing runs in the cloud. Expected 2-3 days.
