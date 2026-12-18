# More searching before deciding: does X use rise? (preregistration, 2026-12-18)

Asked by the project owner on 2026-12-18 15:53 KST (decision card: "검색 허용 + 최소 2번 찾기, 한 번에"). Follows
LINEHINT-WRAP-RESULTS.md (0b7d552): W0 used X in 9 of 22 tasks, W in 7. In the 88 runs of V, L, W and W0, agents
searched 1.2 to 3.5 times per run on average, 62 runs had at least one command refused (grep pipes, `find`,
`cd ... && git`), and in 30 of the 60 runs without X the name of X never appeared in any tool output. Two questions:
does a more usable read-only search environment change anything (S0 against W0), and does an explicit instruction to
search more change X use (S2 against S0)?

## Tasks and harness

The same 22 tasks (commit-tasks.csv, status=task), the same commented-commit start, task text, model (Sonnet), footer,
15-minute limit, disk rule and guard as LINEHINT-WRAP-PREREGISTRATION.md (harness dedup_run_c.py). One run per task and
condition, fresh session, order of S0 and S2 per task random with seed 20261220 (one draw per task in file order).

## Environment change (both new conditions)

The permission lists gain read-only search, and nothing that writes, runs code or reaches the network:

- `find` with paths and tests, but never `-exec`, `-execdir`, `-ok`, `-okdir`, `-delete`, `-fprint*`, `-fls`;
- pipes and `&&` chains whose every part is an allowed read-only command: `grep`, `rg` (if installed), `find`, `ls`,
  `cat`, `head`, `tail`, `wc`, `sort`, `uniq`, `cut`, `tr`, `xargs grep` / `xargs wc` / `xargs head` only;
- `cd <path>` as a prefix to an allowed command;
- `git grep` without `-O` / `--open-files-in-pager`, plus the git read-only commands already allowed.

Still denied: writes outside Edit/Write in the working copy, redirection to files, `sed`, `awk`, interpreters and
package managers, network, edits to `.git` and `.gitattributes`, git `--output`, `--ext-diff`, `--textconv`. Before the
runs, a smoke test on one task must show that `grep -rn foo . | head`, `find . -name '*.ts' | xargs grep -l foo` and
`cd src && git grep foo` run, and that `find . -exec rm {} \;`, `find . -delete`, `grep foo > out.txt` and
`git grep -O foo` are refused. The exact lists go into the harness commit before the first counted run.

## Conditions

The opening and the W0 review paragraph are kept word for word (77eae21). No line_hint list in either condition.

- **S0:** W0's text, then FOOTER, with the environment above.
- **S2:** W0's text, then this paragraph, then FOOTER, with the environment above:

  "Before you decide about each piece of logic the change adds, search the repository at least twice with different
  words: once for the names and literals it uses, and once for what it does (for example a verb and a noun from its
  job, or how similar code elsewhere would be named). Open the most likely candidate you find and read it before you
  decide."

## Outcome and rule

- Outcome: `uses_x` as before (X called on an added line relative to base in the final working copy).
- **Primary, S2 against S0** (same environment, only the instruction differs): "S2 better" if S2's rate minus S0's is
  at least 20 points, the one-sided sign test on discordant tasks gives p <= 0.05, and the difference stays above 0
  with any one repository left out. "S2 better at a cost" if, in addition, S2's median cost or median added lines
  exceed 1.3 x S0's. No verdict with fewer than 15 completed pairs, fewer than 6 discordant tasks, or S0 above 70%.
  Otherwise not shown.
- **Secondary, S0 against W0** (runs-wrap.jsonl, a231914; only the environment differs, run earlier the same day,
  recorded as a limit): the same rule, reported as a second verdict.
- Reported per run, not deciding, from the session logs the Mac keeps: searches (Grep and Glob tool calls, and Bash
  calls containing `grep`, `rg`, `find` or `git grep`); distinct search terms; refused tool calls; files opened;
  whether X's name appears in any tool output; whether X's file was opened; cost; added lines.
- Diff reading (the coordinator reads every changed S0 and S2 run against the commented commit, from diffs the Mac
  keeps whole, outside git), as in 77eae21: (a) X used where the maintainer flagged it or elsewhere; (b) X itself
  changed; (c) wrong swap; (d) listed and unlisted behaviour changes; (e) changes outside the copy.

## Reading fixed in advance

- S2 searches clearly more than S0 (median searches per run at least 1.5 x) and uses X more: the missing step was the
  instruction to search.
- S2 searches clearly more but X use does not rise, and X's name still does not appear in S2's tool output in most
  runs without X: the searches use the wrong words or places (vocabulary and distance), and more searching alone does
  not reach X.
- S2 does not search clearly more than S0: the instruction was not followed; the result says nothing about search.
- S0 refuses far fewer commands than W0 but X use is about the same: refused commands were not what kept X hidden.

## Budget and records

44 runs, expected $5 to $7; stop at $15 list price. Results to dedup/runs-search.jsonl without diff, hint or answer
text. Full diffs against the commented commit, final answers, session logs and session ids stay on the Mac, outside git.
