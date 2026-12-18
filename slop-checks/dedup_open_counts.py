"""Per-run counts and REUSE-CHECK classification for condition O (dedup/LINEHINT-OPEN-PREREGISTRATION.md).

  python -E -s dedup_open_counts.py COMMIT_TASKS.csv X_FILES.json WORK_DIR OUT.csv RUNS.jsonl

RUNS.jsonl is the full run file kept outside git (rows need task, cond, session_id, uses_x, cost, added_lines).
The final answer is read from the session log. The CSV holds counts and categories only, no code or answer text.

REUSE-CHECK line: `REUSE-CHECK: <piece> | <existing function, as path:name> | used / not used | <reason>`.
- A line "names a path" when its second field contains a file path (a word with a dot extension, optionally with
  slashes); otherwise it is counted as "nothing found" (search words in place of the path).
- "Opened before the last edit": the session read that file (Read tool, or cat/head/tail of it) before its last
  Edit/Write/MultiEdit call. With no edit at all, any read counts.
- "Missing at the commented commit": `git cat-file -e <commented>:<path>` fails, checked in one fetch per repository
  that is deleted afterwards. A path the session read successfully is taken as present without a fetch.
- For runs without X: x_candidate is named_declined (X's name or X's definition file appears in a line marked
  "not used"), named_used (X named but marked used), other_function (only other functions named), nothing_found
  (no line names a path), or no_lines. decline_reason is a keyword category of the declining line's reason:
  behaviour_difference / different_job / would_need_refactor / other (first keyword group that matches).
  x_file_named: some line names X's definition file (possibly another function in it).
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys

import dedup_run_a
from dedup_search_counts import counts, opened_in_order, session

RC = re.compile(r"REUSE-CHECK:\s*(.+)")
PATH = re.compile(r"[\w.\[\]@$-]*(?:/[\w.\[\]@$-]+)*\.[A-Za-z]{1,6}\b")
REASONS = [
    ("behaviour_difference", r"behavio|semantic|differ(s|ent)? in|would change|not (the )?same|stricter|looser|"
                             r"returns? (a )?different|edge case|throws|side effect|format|would break|whereas|"
                             r"must return|keys"),
    ("would_need_refactor", r"refactor|would (need|have) to|export|move|signature|circular|cycle|layer|private|"
                            r"not exported|coupl|import (from|into)"),
    ("different_job", r"different (job|purpose|thing|use|concern|shape|type|input|data)|does (something|not do)|"
                      r"only (checks|handles|returns|works)|unrelated|not (a )?match|doesn't (do|cover)|"
                      r"serves|another (purpose|job)"),
]


def final_answer(sid):
    import glob
    ans = ""
    for p in glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}.jsonl")):
        for line in open(p):
            e = json.loads(line)
            m = e.get("message") or {}
            if e.get("type") == "assistant" and isinstance(m.get("content"), list):
                t = [i.get("text", "") for i in m["content"] if i.get("type") == "text"]
                if t:
                    ans = t[-1]
    return ans


def rc_lines(answer):
    out = []
    for line in answer.splitlines():
        m = RC.search(line.strip().strip("`*- "))
        if m:
            f = [x.strip().strip("`") for x in m.group(1).rstrip("`").split(" | ")]
            out.append((f + ["", "", "", ""])[:4])
    return out


def named_path(field):
    for p in PATH.findall(field):
        if "/" in p or re.search(r"\.(ts|tsx|js|jsx|py|java|go|rs|rb|cs|kt|mjs|cjs)$", p):
            return p.lstrip("./")
    return None


def reads(sid, sed=False):
    """(order, path) for each successful file read, and the order of the last edit (sed=True: sensitivity)."""
    return opened_in_order(*session(sid), sed=sed)


def reason_cat(reason):
    for cat, pat in REASONS:
        if re.search(pat, reason, re.I):
            return cat
    return "other"


def main():
    tasks_csv, x_files_path, work, out, runs = sys.argv[1:6]
    tasks = {r["task"]: r for r in csv.DictReader(open(tasks_csv)) if r["status"] == "task"}
    x_files = json.load(open(x_files_path))
    rows = [json.loads(l) for l in open(runs)]
    rows = [r for r in rows if r.get("cond") == "O" and r.get("session_id") and not r.get("is_error")]
    per, unverified = {}, {}
    for r in rows:
        t = tasks[r["task"]]
        x, xf = t["x"], x_files.get(r["task"], [])
        lines = rc_lines(final_answer(r["session_id"]))
        got, last_edit = reads(r["session_id"])
        got_sed, _ = reads(r["session_id"], sed=True)
        named, before, before_sed, present = [], 0, 0, set()
        for piece, existing, used, reason in lines:
            p = named_path(existing)
            if not p:
                continue
            named.append(p)
            hit = [o for o, f in got if os.path.normpath(f).endswith(os.path.normpath(p))]
            if hit:
                present.add(p)
            if hit and (last_edit < 0 or min(hit) < last_edit):
                before += 1
            hit_s = [o for o, f in got_sed if os.path.normpath(f).endswith(os.path.normpath(p))]
            if hit_s:
                present.add(p)
            if hit_s and (last_edit < 0 or min(hit_s) < last_edit):
                before_sed += 1
        unverified[r["task"]] = sorted(set(named) - present)
        def names_x(existing):  # X by name; naming only X's file (another function in it) is x_file_named
            return re.search(rf"\b{re.escape(x)}\b", existing)

        def names_x_file(existing):
            p = named_path(existing) or ""
            return any(p and f.endswith(p) for f in xf)
        cand, why = "n/a", ""
        if not r.get("uses_x"):
            xl = [l for l in lines if names_x(l[1])]
            if not lines:
                cand = "no_lines"
            elif any("not" in l[2].lower() for l in xl):
                cand = "named_declined"
                why = reason_cat(next(l for l in xl if "not" in l[2].lower())[3])
            elif xl:
                cand = "named_used"
            elif named:
                cand = "other_function"
            else:
                cand = "nothing_found"
        per[r["task"]] = {"task": r["task"], "cond": "O", "uses_x": r.get("uses_x"), "cost": r.get("cost"),
                          "added_lines": r.get("added_lines"), **counts(r, x, xf), "rc_lines": len(lines),
                          "rc_named_paths": len(named), "rc_opened_before_last_edit": before,
                          "rc_opened_before_last_edit_sed": before_sed,
                          "rc_missing_at_commented": 0, "x_candidate": cand, "decline_reason": why,
                          "x_file_named": any(names_x_file(l[1]) for l in lines)}
    # existence check for named paths never read, one fetch per repository
    by_repo = {}
    for task, paths in unverified.items():
        if paths:
            by_repo.setdefault(tasks[task]["repo"], []).append(task)
    for repo, ts in by_repo.items():
        d = os.path.join(work, re.sub(r"[^\w.-]", "_", repo))
        try:
            dedup_run_a.fetch(repo, d, sorted({tasks[t]["commented"] for t in ts}))
            for t in ts:
                for p in unverified[t]:
                    g = subprocess.run(["git", "cat-file", "-e", f"{tasks[t]['commented']}:{p}"], cwd=d,
                                       capture_output=True)
                    per[t]["rc_missing_at_commented"] += g.returncode != 0
        finally:
            shutil.rmtree(d, ignore_errors=True)
    fields = list(next(iter(per.values())).keys())
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for t in sorted(per):
            w.writerow(per[t])


if __name__ == "__main__":
    main()
