# Open the closest existing function and say why: does X use rise? (preregistration, 2026-12-18)

Asked by the project owner on 2026-12-18 17:03 KST ("추가한 함수마다 비슷한 기존 함수를 하나씩 열어서 읽고, 그 경로를
쓸지 말지 이유를 적어라 ... 검증하기 위한 계획을 세워보자"); plan approved on the decision card at 17:09 KST ("이 계획대로
시작": run only the new condition and compare it with the existing S0 runs). Follows LINEHINT-SEARCH-RESULTS.md
(d71353a): asking for "at least two searches" barely changed behaviour because most W0 runs already searched twice
(18 of 22); in most runs without X, X's name showed up in some tool output but X's definition file was opened in only
one such run per condition.

## Tasks and harness

The same 22 tasks (commit-tasks.csv, status=task), the same commented-commit start, task text, model (Sonnet), footer,
15-minute limit, disk rule and guard, and the same read-only search permissions as S0 (harness 63e8971). One run per
task, fresh session.

## Condition

- **O:** S0's text word for word, then this paragraph, then FOOTER:

  "Before you decide about each piece of logic the change adds (each new function, and each block of five or more
  added lines inside an existing function), find the existing function in this repository that is closest to it, open
  the file that defines it and read that function. Then, at the end of your final answer, write one line per piece:
  `REUSE-CHECK: <piece, as file:line> | <existing function, as path:name> | used / not used | <one-line reason>`.
  If you find nothing close for a piece, write the search words you tried in place of the path."

- **Control:** the S0 runs already made (runs-search.jsonl, 38778fb), same environment and the same day.

Format check: before the counted runs, the Mac runs O once on one of the 22 tasks to see that the REUSE-CHECK lines
come out parseable. That run is discarded. The paragraph may be changed once, at this point only, for format; any
change is committed before the counted runs.

## Manipulation check (decided before looking at X use)

O counts as followed if all three hold: (1) at least 18 of 22 answers contain REUSE-CHECK lines; (2) median files
opened per run (search-counts.csv definition) is at least 2 x S0's; (3) at least 80% of the paths named in REUSE-CHECK
lines were opened (Read tool or cat/head/tail of that file) in the session log before the session's last edit. If the
check fails, the result is "instruction not followed" and X use is reported but not judged.

## Outcome and rule

- Outcome: `uses_x` as before.
- **O against S0:** "O better" if O's rate minus S0's is at least 20 points, the one-sided sign test on discordant
  tasks gives p <= 0.05, and the difference stays above 0 with any one repository left out. "O better at a cost" if, in
  addition, O's median cost or median added lines exceed 1.3 x S0's. No verdict with fewer than 15 completed pairs or
  fewer than 6 discordant tasks. Otherwise not shown.
- Reported, not deciding, for each O run without X, from its REUSE-CHECK lines and log: X named as the candidate and
  declined (with the reason given), another function named, or nothing found; X's definition file opened or not.
  Also: REUSE-CHECK paths that do not exist at the commented commit; cost; added lines; searches; files opened.
- Diff reading as before: (a) X at the flagged place; (b) X itself changed; (c) wrong swap; (d) listed and unlisted
  behaviour changes; (e) changes outside the copy.

## Reading fixed in advance

- Opening rises and X use rises: the gap was not opening the candidate.
- Opening rises, X use does not, and X is rarely the named candidate: agents open the wrong candidate (vocabulary or
  distance); better candidates must come from outside the agent.
- X is often the named candidate but declined: the gap is the decision (behaviour differences, reluctance to change
  code), not finding.

## Budget and records

22 runs, expected $3 to $4; stop at $10 list price. Results to dedup/runs-open.jsonl without diff, hint or answer text;
per-run counts and REUSE-CHECK classifications (no code text, no answer text) to a CSV. Full diffs, answers and logs stay
on the Mac outside git.
