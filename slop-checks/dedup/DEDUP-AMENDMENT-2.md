# Dedup demo, amendment 2 (2026-12-18, after the pilot, before the main run)

Pilot (P 1-3, A 1-2, all four conditions; dedup/pilot-runs.jsonl, left out of the verdicts) ran without harness
errors after amendment 1. No wording of I, R or H changes. Pilot cost US$1.95 (about $0.4 a task), so the main run
(39 P and 21 A tasks) is expected near US$25, under the US$120 ceiling: no cut.

Harness hardening for the main run (the agent reads third-party repositories, so its tools are narrowed; the same in
every condition):

- Edit and Write are allowed only inside the working copy (`Edit(./**)`, `Write(./**)`); tested: a write outside it
  and `git diff --output=<outside>` were both refused while an in-tree edit succeeded.
- Denied: `git ... --output`, `--ext-diff`, `--textconv`, and edits to `.git/`, `.gitattributes`, `.gitconfig`.
- The agent's git runs with no system or user config and `cat` as pager; the harness's own git runs with
  `core.fsmonitor`, `core.hooksPath` and `diff.external` cleared.

The pilot ran before part of this (P 1-3 and A 1 with unscoped Edit/Write, A 2 scoped); its runs are not judged.
Pilot reading (not a verdict): N already used X in 3 of 5 pilot tasks, so the "rate(N) > 0.70: no verdict" rule may
apply to P.
