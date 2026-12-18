# Searching at part size: split into parts, or match helper bodies (preregistration, 2026-12-18)

Asked by the project owner on 2026-12-18 21:34 KST ("둘다 한번에 세"), after JOBSEARCH-RESULTS.md (bbed73d): describing
the change in steps did not put X in the list more often (A 4, B 9, C 9, union 12 vs line_hint 12) because the step
describer wrote feature-sized steps and bundled jobs, so X's small job (run a command, check a type, count bits) was
never a step of its own. Both arms here work at part size. No agent runs.

## Tasks, candidates, baseline

As in JOBSEARCH-PREREGISTRATION.md (f505ccc): the 22 tasks of commit-tasks.csv, the base-to-commented diff without test
files, callable functions and methods at the base from line_hint's index with its edited-function exclusion, X found
if a listed candidate has X's name (and file where ambiguous). Baseline line_hint: 12 of 22. Every list is capped at 40
candidates, the baseline's maximum.

## Arm P: split into parts, then search by name and by job

1. Claude (Sonnet, `claude -p`, no tools) reads the diff only and lists at most 20 parts. A part is one condition, one
   computation, one call with its argument preparation, or one data transformation, never a whole function. For each
   part: its location (file and line range), the code words it uses, and one plain sentence of its job without
   identifiers from the diff ("check whether an attribute type is numeric"). It never sees X, the maintainer comment or
   the task title.
2. Per part, a pool of up to 30 candidates: the top 10 by BM25 of the part's code words over function bodies and call
   sites (line_hint's features), the top 10 by BM25 of names that Haiku guesses for the part's job over candidate name
   tokens, and the top 10 by BM25 of the job sentence over Haiku one-line job summaries of candidates (summaries made as
   in JOBSEARCH arm C, for every function that enters a pool, at most 300 per task).
3. Haiku sees the part's code, its job sentence and the pool (name, signature, summary) and picks up to 2. The list is
   the union over parts, at most 40.

## Arm I: helper bodies inlined in the new code (deterministic, no model)

1. Helpers: functions and methods at the base whose body is at most 15 non-blank lines and at least 5 tokens after
   normalisation, from line_hint's index.
2. Normalisation (tree-sitter tokens): parameters become `P`, other local identifiers `V`; called names, member names
   after `.`, literals, keywords and operators are kept; `return`, comments and the signature are dropped.
3. The added lines of each diff hunk are normalised the same way (identifiers declared in the hunk become `V`, others
   are kept). For each helper, the score is the highest Jaccard similarity of token 3-gram sets between the helper body
   and any window of added tokens whose length is 0.7 to 1.5 times the helper's.
4. Helpers with a score at or above a threshold fixed on the development tasks are listed, highest first, at most 40
   per task.

## Development and freeze

Both arms are written and checked on the 6 development tasks of line_hint_eval.py (never part of the 22), using each
task's original draft diff. At most two rounds of changes (wording for P; normalisation details, minimum size and
threshold for I). Then prompts, rules and the threshold are committed before any of the 22 tasks is run. One run per
task and arm (Claude CLI output is not deterministic; recorded as a limit).

## Outcome and rule

- Per arm: tasks whose list contains X. Also: X's rank; for P, whether X entered any part's pool and how many parts
  were listed; for I, X's score and whether X qualified as a helper (size limits); median list size; cost; the union
  P or I; the union with line_hint; the count on the 6 tasks where X's name never appeared in O's tool output.
- An arm **passes** if X is in its list for at least 16 of 22 tasks with a median list size of at most 40. If none
  passes, part-size search is not shown to put X in front more often than code words, and agent runs with these lists
  are not proposed. If one passes, handing its list to the agent needs its own approval.

## Budget and records

Arm I costs nothing; arm P is expected at $3 to $8. Stop at $15 list price. Depth-1 fetches deleted after use, disk
guard as before. Git gets only ranks, names, paths, scores and counts (dedup/parts-*.csv). Part sentences, summaries and
code stay on the Mac outside git.
