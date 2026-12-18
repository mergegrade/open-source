# Finding existing functions by what they do, not by name (preregistration, 2026-12-18)

Asked by the project owner on 2026-12-18 17:52 KST ("우선 에이전트 없이 먼저 테스트를 해보자. 셋다 한번에"), after
LINEHINT-OPEN-RESULTS.md (928025b) and a count of the agents' search words: 80 to 90% of the words agents searched for
were names already written in code, almost none described what code does, and asking for "search by what it does"
(S2) did not change that. In 6 of the 14 O runs without X, X's name never appeared in any tool output. No agent runs
here: this step only asks whether a candidate list built from what code does contains X more often than the current
code-word list.

## Tasks, input and baseline

- The 22 tasks of commit-tasks.csv (status=task). Input per task: the diff from the base to the commented commit,
  test files left out, exactly the code the maintainer reviewed.
- Candidates: callable functions and methods at the base, as line_hint indexes them (slopc_functions, the same
  exclusion of functions the diff edits). X counts as found if any candidate in the final list has X's name (and, where
  the name is ambiguous, X's file, as in line_hint_eval.py).
- **Baseline:** line_hint (frozen e3fdc77) on the same diffs: X in the list for 12 of 22 tasks (runs-commit.jsonl,
  `list_has_x`). Its list is at most 8 queries x 5 candidates.

## Shared first step: describe the change in steps

Claude (Sonnet, `claude -p` on the Mac, no tools) reads the diff only and writes at most 8 steps, each with its
location (file and line range) and one plain sentence of what the step does, without using identifiers that appear in
the diff ("run a shell command and return its output", "check whether an attribute's type is numeric"). It never
sees X, the maintainer's comment, the task title or any other file.

## Three arms (each list at most 8 steps x 5 candidates, like the baseline)

- **A, guessed names:** for each step, Claude (Haiku) guesses 10 names a function doing that job could have in this
  repository, in the diff's language and naming style. Candidates are ranked by BM25 over their name tokens with the
  guessed names as the query; top 5 per step. No model sees candidates.
- **B, nearby code:** the pool is every function defined in the directories of the changed files plus every function
  the changed files already call at the base. Haiku sees each step sentence and, for the pool (capped at 300 by BM25
  of the step sentence over name, signature and first doc line), name, signature and first doc line; it picks up to 5
  per step.
- **C, job summaries:** the pool per task is the union of A's top 50, B's pool, the top 100 by BM25 of the step
  sentences over function bodies, and the baseline's top 100, capped at 300 per task (in that order of priority).
  Haiku writes a one-line summary of what each pool function does from its body, told to describe behaviour rather
  than repeat the name. For each step, Haiku sees the step sentence and the pool's summaries (with names) and picks up
  to 5.

## Development and freeze

Prompts are written and checked on the 6 development tasks of line_hint_eval.py (round 1, never part of the 22), using
each task's original draft diff. At most two rounds of wording changes, then the prompts, pool rules and caps are
committed before any of the 22 tasks is run. One run per task and arm; model outputs are not repeated (recorded as a
limit: Claude CLI output is not deterministic).

## Outcome and rule

- Per arm: the number of the 22 tasks whose final list contains X. Also reported: X's rank inside its step; for B and
  C, whether X was in the pool (pool recall, separating "pool missed it" from "picker missed it"); median list size;
  the union of A, B and C; cost.
- An arm **passes** if X is in its list for at least 16 of 22 tasks (the baseline has 12) and its median list size is
  at most 40. If none passes, "finding by what code does" is not shown to put X in front of the agent more often than
  code words, and agent runs with these lists are not proposed. If one or more pass, the next step (handing the best
  arm's list to the agent) needs its own approval.
- Reported but not deciding: the 6 tasks where X's name never appeared in any O tool output, as a separate count.

## Budget and records

Expected $3 to $8 (Sonnet for 22 + 6 step descriptions, Haiku for name guesses, picks and up to 300 summaries per
task). Stop at $15 list price. Repositories fetched at depth 1 and deleted after use, disk guard as before. Git gets
only ranks, names, file paths and counts (dedup/jobsearch-*.csv). Step sentences, summaries, prompts' outputs and code
stay on the Mac outside git.
