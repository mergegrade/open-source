# GoodCodeBench check: is using the function a reviewer names rewarded by independent judges?

Status: preregistered 2026-12-21 (owner card "둘 다, 앞의 것부터", 13:33 KST). Step 1 only, no model calls.
Written before opening any GoodCodeBench patch for this question. (The patches and judge votes were used in
grader-validity V6, 12-11, for a different question: MergeGrade scores vs approval. Nothing about symbol use
was looked at.)

## Why

Twins Amendment 2/3: on real PR tasks, agents miss an existing function mostly because they never open its file,
and Amendment 3 asks whether naming it (path:name) gets it used. Neither study has an independent quality judge.
GoodCodeBench (arXiv 2612.07307) has 100 tasks that start from a real reviewer comment, 1,258 candidate patches
from 14 models, and 3 LLM judges' pass votes plus a test gate. Many comments name an existing symbol to use. So it
can answer, without new runs: (a) how often agents use the symbol a reviewer names, and (b) whether patches that
use it are approved more often than other patches for the same task.

## Tasks (fixed here, from the public `data/tasks.jsonl` comment text only)

"Pointer tasks": the comment asks the patch to use, reuse, move into or rework a named entity that the comment
treats as existing. Labelled by hand from the comment text; target symbols in the second column.

| task (repo#comment) | target symbol(s) |
|---|---|
| tessellation#2717994910 | trieRef |
| ain#1028043823 | GetMajorityFromAttributes, GetQuorumFromAttributes |
| pulsar#3505205706 | LongBitmap |
| contao#2459042154 | DcaExtractor |
| diesel#2721231640 | primary_key |
| efcore#4417730291 | ProviderValueComparer |
| duckdb#4440329268 | ColumnData::Fetch (matched as `Fetch(` in a file that names ColumnData) |
| llama.cpp#4644809775 | llama_prec_policy |
| go-azure-sdk#1409055185 | CheckAzVersion |
| openvino#1060618453 | rtEnv |
| RepoSense#1472205280 | RepoConfiguration |
| scala-js#2573493434 | isExpressionInternal |
| scala3#1016525825 | transformIdent |
| smithy-swift#1010508361 | WaiterRetryer |
| elasticmq#1219124477 | QueueManagerActor |

A target that does not occur in the repository at `start_sha` (git grep, word match) is dropped, and so is a task
left with no target. ApsimX tasks are not in the released patches.

## Measures

- **uses_target** per patch: an added line of the patch contains a target as a whole word (any target counts).
  Language-agnostic text match; this is a proxy, like uses_x in the twins study.
- **approved**: `resolved_3of3` (3 of 3 judges pass and the test gate), as in V6. Secondary: number of pass votes.

## Analysis (`gcb_pointer.py`, committed before the patches are read)

- **Uptake (descriptive):** share of patches with uses_target, overall, per task and per model.
- **Main test:** within-task association of uses_target with approved: conditional logistic regression with task
  strata, covariate log(1 + changed lines). Informative tasks = tasks with both values of uses_target and of
  approved.
  - **Supported** if OR > 1 with 95% CI lower bound > 1 and at least 8 informative tasks.
  - **Against** if the CI upper bound is < 1.
  - **Inconclusive** otherwise, or with fewer than 8 informative tasks.
- **Secondary:** within-task difference in approval rate (uses − not uses), task-level bootstrap CI; the same with
  pass votes as the outcome; the 20 duplication-category tasks alone (descriptive, Lizard duplication Δ against
  approval).

## Reading fixed in advance

- Supported: independent judges reward acting on a pointed reuse finding, so a MergeGrade finding that names the
  existing function is aimed at something that matters. Then step 2 (agents rerun on GoodCodeBench tasks with and
  without the reuse sentence, judged by tests and judges) gets its own preregistration.
- Against or inconclusive: GoodCodeBench does not back the pointer route; step 2 is not proposed on this basis.
- Uptake is reported next to Amendment 3's P result as an outside reference, not as a test.

## Data handling

The gated dataset (PeiyangLiu/GoodCodeBench-Runs) stays outside git: patches mix GPL/AGPL code. Git gets task ids,
target labels, and per-run numbers (model, task, uses_target, approved, votes, changed lines) only. Runs after
twins Amendment 3 finishes, on whichever Mac holds the data, without using the Mac mini for heavy work.
