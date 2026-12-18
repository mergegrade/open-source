# Dedup demo, amendment 3 (2026-12-18, during the P main run; harness only)

1. **First main attempt crashed** on P4 (firebase listGroups) before writing any row: amendment 2's hardening passed
   `-c diff.external=` (empty), and git then tried to run an empty external diff program in the harness's own
   `git diff`. Fixed with `--no-ext-diff --no-textconv` and `core.fsmonitor=false`. The crashed run's N agent call
   left no row; P4 was run again from scratch. Log kept outside git (void-main-crash-diff-external.log).
2. A harness failure on one task is now logged and the task left for a rerun instead of stopping the run.
3. From the second third of P on: the agent may not edit the worktree's `.git` file itself; the harness checks that
   `.git` still points where it was set up before each of its git calls, and runs git with
   `core.attributesFile=/dev/null`. The first 4 main P tasks ran without this check (their `.git` was unchanged).
4. **Disk stop.** The runner's preregistered guard (stop when free disk < 4 GB) stopped the P main run after 4 of 39
   tasks: free disk fell from 4.8 GB to 3.7 GB during the run from activity outside this experiment (its worktrees
   are deleted after each task; scratch use stays under 10 MB). The run resumes from where it stopped once there is
   room; nothing already run is repeated.
