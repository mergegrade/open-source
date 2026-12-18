# Mark tracker (stage 0 of the 12-18 plan)

A mark is one finding of the six deterministic rules MergeGrade already reports (function over
60 lines, cognitive complexity over 15, nesting over 4, type bypass, file over 400 lines, unused
name), tied to a function by its qualified name.

| file | what it does |
|---|---|
| `marks.mjs` | marks of one TypeScript or JavaScript file version; imports the rules from an analyzer checkout (`ANALYZER_DIR`), copies none |
| `py_marks.py` | the same for Python (ast, complexipy 9.0.0, ruff 0.17.6) |
| `marks.py` | `introduced` (marks a change put on its changed lines) and `state_later` (remains, fixed, deleted) |
| `marks_git.py` | both applied to a Git checkout: one commit against its first parent, and the state at a later revision; follows a function by its longest lines when its name and body changed (`elsewhere`: the mark lives on in another function) |
| `CHECK.md` | the tool check by two readers, written before its pool was collected |
| `check_pool.py`, `check_pick.py` | the pool and the 50 items of that check (`--retry` for the second pool) |
| `check_prompts.py`, `check_read.py`, `check_verdict.py` | the readers' prompts (built where the readers run, never committed), the two readers, the verdict |

Tests: `node --test marks/test_marks.mjs` and, from this folder, `python3 -m unittest test_marks`
(needs node, an analyzer checkout with its dependencies, ruff and complexipy).

Rules a reader should know: a mark is introduced only when it sits on lines the change added
(the whole function for the two whole-function rules); a function whose body existed before the
change and did not become more numerous is "moved", not introduced; "deleted" (file or function
gone) is counted apart and never as fixed.

Reader check (12-18): fail twice. First check 15 of 40 real items confirmed; after one change
(CHECK.md, Amendment 2) the retry on a new pool confirmed 25 of 40 (34 needed): introduced 18 of
20, fixed 3 of 10, deleted 4 of 10. No experiment uses the tracker; following a mark forward in
time is the part that does not hold.
