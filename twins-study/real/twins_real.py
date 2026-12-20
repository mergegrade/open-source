"""Amendment 2: the T3 sentence on real-PR tasks (source M), N against T3, with the six-aids harness.

  DEDUP_DIR=<open-source checkout of claude/project-thread-wsecnd>/slop-checks/dedup \
  python3 -E -s twins_real.py TASKS.jsonl AIDS_DIR OUT_<split>.jsonl WORK --split dev|eval --conds N,T3

Reuses slop-checks/dedup/sixaids_run.py unchanged (same tasks, worktrees, permissions, Sonnet, 20 minutes, scorer
uses_x) and only adds condition T3: the task text, the T3 sentence of Amendment 1, then the standard footer, no notes.
Changes to the six-aids module are monkeypatches in this process: the T3 condition, a spend stop for this study,
and no development cost gate (that gate belongs to the six-aids plan).
"""
import os
import sys

sys.path.insert(0, os.environ["DEDUP_DIR"])
import sixaids_lib as L  # noqa: E402

L.STOP_USD = float(os.environ.get("TWINS_REAL_CAP", "110"))
L.DEV_COST_PER_RUN = 1e9
import sixaids_run as R  # noqa: E402

T3 = ("Before you finish, check the code you added against the functions the repo already has and list any that look "
      "like them. Deal with each real finding (reuse or generalise the existing function), and check again until "
      "nothing real is left.")
R.ALL = R.ALL + ["T3"]
_applicable, _prompt, _place = R.applicable, R.prompt_for, R.place_notes
R.applicable = lambda t, aids, pre, chain: set(_applicable(t, aids, pre, chain)) | {"T3"}
R.prompt_for = lambda cond, t, note: "\n\n".join([t["prompt_task"], T3, R.dedup_run.FOOTER]) if cond == "T3" else _prompt(cond, t, note)
R.place_notes = lambda cond, t, aids, wt, prev: None if cond == "T3" else _place(cond, t, aids, wt, prev)

if __name__ == "__main__":
    R.main()
