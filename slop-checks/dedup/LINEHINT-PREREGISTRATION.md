# Line-level reuse hint, stage 1: can a tool pick X from the lines the agent added? (preregistration, 2026-12-18)

Approved by the project owner on 2026-12-18 13:29 KST ("좋아. 실험 진행해.") after the dedup demo (DEDUP-RESULTS.md,
e6a301d) gave no verdict for I, R or H. Stage 1 is offline: no agent run, no model call, no cost. Stage 2 (an agent run,
N against a line-level hint) is preregistered separately, and only if stage 1 passes.

## Why

- On the 21 actual tasks (A), H's list was empty for 12: the agent edited lines inside existing functions, and H only
  queried new or mostly rewritten functions. Where H's list was not empty, X appeared once in 9.
- Maintainers point at a few lines ("use X here"), not at whole functions (C2, SLOPC2-STEP0-STOP.md).
- RepoReuse (arXiv 2609.35357): an interface list (signature, return, behaviour) raised reuse only of functions that
  were in the list. So the list has to contain X before any wording matters.

## The tool (line_hint.py, no model)

Input: a repository at the task's base commit and a unified diff against it (`-U0`, as stored in runs.jsonl).

1. **Queries.** Each hunk of the diff in a checked source path (slopc_functions `checked` and `family`) is a query; hunks
   of one file whose new-side lines are at most 3 apart are merged. A query longer than 40 added lines is split into the
   functions tree-sitter finds in its added text (the rest is one more query). Queries with fewer than 3 features are
   dropped. At most 8 queries per task, the ones with the most features.
2. **Features** of a piece of code: identifier words (camelCase and snake_case split, stop words removed, as
   dedup_hint.words), plus exact tokens for called names (`call:name`), string literals of 3 to 40 characters
   (`str:...`) and UPPER_CASE names of 4+ characters (`const:NAME`).
3. **Candidates.** Every function and method tree-sitter finds in the base's checked source paths. A candidate's
   document is its own body's features plus the features of up to 10 of its call sites in the base (the call line and
   2 lines on each side), so a helper is also found by code that looks like the places that already call it.
4. **Excluded:** base functions that enclose a hunk's old-side position (the function the agent was editing).
5. **Ranking:** BM25 (k1 1.2, b 0.75) of the query's features against every candidate; top 5 with score above 0 per
   query. Shown as `path:line name(signature) - first doc line`, plus up to 2 existing call sites `path:line`.

## Data

- **Primary: A, N diffs.** The 21 A tasks of the main run, each with the N condition's stored diff (runs.jsonl,
  e6a301d) against the recorded base. Two diffs are empty (vm0#6081, policyengine-us#6897) and one is cut at 20,000
  characters (vm0#5971); they stay in the denominator.
- **Secondary: round-2 drafts.** The 23 round-2 tasks, with the diff from base to the commit the maintainer commented on
  (as in reuse_draft_bm25.py, where whole-function BM25 found X in the top 5 for 11 of 23).
- **Development: round-1 drafts not in A or round 2.** ioBroker.js-controller#3087, vscode-pull-request-github#7859,
  PrairieLearn#13283, cherry-studio#11379, camunda-modeler#5459 and OpenMetadata#25055 (reuse-f.csv `commented`).
  The tool may be changed at most twice after looking at these, each change recorded below with its reason, before
  the primary data is read. After that the tool is frozen (commit hash recorded below).

## Outcome and rule

- Outcome per task: X is found if a candidate named X (any name in the task's X list) is in the top 5 of any query.
- **Pass:** X found in at least 11 of the 21 A tasks. Then stage 2 is designed and preregistered.
- **Stop:** 10 or fewer. Then the line-level hint is not run with an agent, and the result is reported as is.
- Reported alongside, not deciding: the count among the 17 A tasks with a non-empty diff where N did not call X; the
  secondary drafts; the rank of X in one pooled list per task (best score over queries); the number of entries shown
  per task (median and maximum); an ablation with identifier words only and no call sites; seconds per task.

## Changes after development

Development result (dedup/linehint-dev.csv): X in the top 5 of a query for 3 of 6 (vscode-pull-request-github rank 3,
cherry-studio 2, OpenMetadata 1; ioBroker best 10, PrairieLearn 90, camunda's X was the function the draft edited, so
excluded). Words only: the same 3.

- No change to the tool. One fix to the evaluation script, not the tool: round-1 task files store X as a string, which
  was first read as a set of characters (0 of 6); X is now read as a name list (line_hint_eval.py `x_names`).
- Frozen: line_hint.py and line_hint_eval.py as of the commit that adds this section.
