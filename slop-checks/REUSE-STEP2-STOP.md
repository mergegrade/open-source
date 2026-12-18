# Reuse list experiment round 2: stop at the list check (Q2), 2026-12-18

REUSE-PREREGISTRATION-2.md (9d277b9) keeps round 1's Q2: before any agent runs, the L list (the 30 functions
nearest the task text) must contain X for at least half of the tasks. Step 1 (7783f6f) left 23 tasks, so Q2 needs 12.
**X is in the 30-list for 4 of 23 tasks (17%)**, so round 2 stops here. No agent ran on the Mac; nothing was spent.

## How the lists were built (as preregistered, unchanged)

- Index: every function of 3+ lines in checked paths at the task's base commit (`slopc_functions`), all families.
- Embedding: jina-embeddings-v2-base-code (int8, 128 tokens), the same model and cache as check C.
- Query: the task text (Copilot original prompt, linked issue, or PR title + first paragraph, with new names removed).
- List: 30 nearest by cosine; candidate count and query fixed, not tuned. Script `reuse_lists.py`, result `reuse2-lists.csv`
  (the lists themselves stay out of git: `reuse2-lists.jsonl`).

## Result

| | tasks |
|---|---|
| X in top 10 | 1 |
| X in top 30 (Q2) | **4** (needs 12) |
| X in top 100 | 6 |
| median rank of X | 458 (of 130 to 65,858 functions) |

Ranks: 8, 16, 25, 30, 43, 67, 168, 176, 244, 385, 444, 458, 529, 545, 630, 720, 837, 1046, 1347, 1661, 2189, 4198, 6393.
In the list: maestro#109 (8), agor#754 (16), vscode-bookmarks#837 (25), vm0#5971 (30).

## Why (checked on one task, not tuned)

On astronomer-cosmos#2467, X `run_command` ranks 385 with the task text, 3 with the query "run a dbt command in a
subprocess and return its output", and 1 with the query "run_command". Retrieval works; the task texts describe the
feature to build, not the helper a reviewer later asked to reuse. A list chosen from the task text alone does not
reach the function, so the agent would rarely see X in condition L.

## What this means

Round 1's preregistered action for a Q2 stop: the list cannot raise reuse, and the "rebuilt code" topic closes here.
A list chosen by a better query (for example from the agent's own draft) would be a new design, not this experiment.
