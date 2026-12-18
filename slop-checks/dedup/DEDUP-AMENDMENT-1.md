# Dedup demo, amendment 1 (2026-12-18, before any A run and before the P main run)

Changes to DEDUP-PREREGISTRATION.md (92721ab). None changes a prompt wording, the outcome or a verdict rule.

1. **Harness: edits were refused.** In the first try at pilot task P1 every Edit was refused (the allow list named only
   Bash patterns), so all four runs left the file unchanged. Those rows are kept outside git as void
   (void-dedup-pilot-edits-refused.jsonl) and P1 was run again. dedup_run.py now allows Read, Glob, Grep, Edit and
   Write explicitly.
2. **Harness: narrower shell.** `find` and `git grep` were removed from the allowed shell commands (`find -exec` and
   `git grep -O` can run programs; the agent reads third-party repositories). Glob and Grep cover search. Planting
   refuses symlinks and paths outside the worktree.
3. **A disk rule.** The preregistered rule compared GitHub's repository `size` (all history) with free disk minus 5 GB.
   With 4.8 GB free it would skip every repository, although a depth-1 fetch of one commit is far smaller than the
   history. The rule is now: skip a repository when 1.5 x the largest base tree among its tasks (sum of blob sizes,
   GitHub trees API) exceeds free disk minus 4 GB; recorded in skipped-A.jsonl. Base trees range from under 1 MB to
   243 MB (tasks-A-order.txt). Repositories are fetched with `git fetch --depth 1` of the base commits only, without
   a checkout, into a folder deleted after the repository's tasks (dedup_run_a.py).
4. **A task texts** were sent by the coordinator with HTML tags written out in words because of a message size limit
   (images as [image], the issue title tag as "Issue title:", comment tags as "Comment by @name:"). That text is given
   to the agent as it is, the same in every condition. The texts stay on the Mac outside git. A text that names an X
   is flagged in the run log (none did). Order: tasks-A-order.txt (repositories shuffled with seed 20261225, tasks of
   one repository together); pilot = A tasks 1 and 2.
