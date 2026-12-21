"""Amendment 3: a pointed reviewer comment (P) against a generic one (G), on the Amendment 2 tasks where N missed X.

  DEDUP_DIR=<open-source checkout of claude/project-thread-wsecnd>/slop-checks/dedup \
  python3 -E -s pointer_real.py TASKS.jsonl N_DEV.jsonl N_EVAL.jsonl OUT.jsonl WORK [--only TASK ...] [--check]
  python3 -E -s pointer_real.py --strip OUT.jsonl GIT_OUT.jsonl

Tasks: condition N of Amendment 2 ran without error, did not use X, and left a non-empty diff (41 tasks).
Start state: a worktree at the task's base commit with N's stored -U0 diff applied (git apply --unidiff-zero, then
git add --intent-to-add after scoring), so `git diff` shows N's change, new files included. The start state is
scored. A task whose diff does not apply, or whose start state already uses X, is left out and recorded (row with
skipped=...).
Each run is a fresh Claude Code session, as in sixaids_run.py (same permissions, Sonnet, 20 minutes, scorer). Prompt:
task text, LEAD, the condition's comment, then the standard footer. Order of G and P per task: one seeded draw per task
over the whole task file (seed 20261221). Stop: list-price spend in OUT at POINTER_CAP (default 40 USD).
--check builds every start state and prints the counts and one rendered prompt pair outline, with no model call.
OUT keeps diffs, prompts and answers and stays on the Mac; --strip keeps per-run numbers only.
"""
import json
import os
import random
import shutil
import sys

sys.path.insert(0, os.environ["DEDUP_DIR"])
import sixaids_lib as L  # noqa: E402
import sixaids_run as R  # noqa: E402
import sixaids_score  # noqa: E402

dedup_run, dedup_run_a = R.dedup_run, R.dedup_run_a
CONDS = ["G", "P"]
CAP = float(os.environ.get("POINTER_CAP", "40"))
LEAD = ("You already made a change for this task in this working copy (see `git diff`). A reviewer left this comment "
        "on it:")
G_TEXT = ("Before you finish, check the code you added against the functions the repo already has and list any that "
          "look like them. Deal with each real finding (reuse or generalise the existing function), and check again "
          "until nothing real is left.")
P_TEXT = ("Your change re-implements logic that `{path}`:`{name}` already provides. Use that function (or generalise "
          "it) instead of your own code. If it truly cannot do the job, say what it lacks and keep your code.")
TEXT_FIELDS = ("diff", "result", "stderr", "prompt", "start_diff")


def comment(cond, t):
    return G_TEXT if cond == "G" else P_TEXT.format(path=t["x_def_path"], name=t["x"])


def prompt_for(cond, t):
    return "\n\n".join([t["prompt_task"], LEAD, comment(cond, t), dedup_run.FOOTER])


def orders(all_tasks):
    rng = random.Random(L.SEED)
    return {t["task"]: rng.sample(CONDS, len(CONDS)) for t in all_tasks}


def n_runs(paths):
    out = {}
    for p in paths:
        for l in open(p):
            r = json.loads(l)
            if r.get("cond") == "N" and not r.get("is_error"):
                out[r["task"]] = r
    return out


def eligible(all_tasks, n):
    return [t for t in all_tasks if t["task"] in n and not n[t["task"]].get("uses_x")
            and (n[t["task"]].get("diff") or "").strip()]


def norm_diff(d):
    """Diff without index lines, for comparing the rebuilt start state with N's stored diff."""
    return "\n".join(l for l in (d or "").splitlines() if not l.startswith("index ")).strip()


def build_start(t, n_row, wt, repo_dir):
    """Worktree at base with N's diff applied; returns (start score, None) or (None, reason)."""
    tt = {**t, "set": "M", "head": t["base"], "repo_dir": repo_dir}
    dedup_run.setup(tt, wt)
    patch = os.path.join(os.path.dirname(wt), os.path.basename(wt) + ".patch")
    with open(patch, "w") as fh:
        fh.write(n_row["diff"] if n_row["diff"].endswith("\n") else n_row["diff"] + "\n")
    try:
        ap = L.hgit(wt, "apply", "--unidiff-zero", "--whitespace=nowarn", patch)
        if ap.returncode:
            return None, "diff_does_not_apply: " + ap.stderr.strip()[:200]
        start = sixaids_score.score(wt, t["base"], t, None)  # leaves the index at HEAD
        ita = L.hgit(wt, "add", "--intent-to-add", "--", ".")  # new files show in `git diff`
        if ita.returncode:
            return None, "intent_to_add_failed: " + ita.stderr.strip()[:200]
        if start["uses_x"]:
            return None, "start_uses_x"
        start["start_matches_n"] = norm_diff(start["diff"]) == norm_diff(n_row["diff"])
        return start, None
    finally:
        os.remove(patch)


def main():
    if sys.argv[1] == "--strip":
        with open(sys.argv[3], "w") as fh:
            for l in open(sys.argv[2]):
                r = json.loads(l)
                fh.write(json.dumps({k: v for k, v in r.items() if k not in TEXT_FIELDS}) + "\n")
        return
    tasks_path, n_dev, n_eval, out, work = sys.argv[1:6]
    only = [a for a in sys.argv[sys.argv.index("--only") + 1:] if not a.startswith("--")] if "--only" in sys.argv else None
    check = "--check" in sys.argv
    work = os.path.abspath(work)  # git worktree add runs in the repository directory
    os.makedirs(work, exist_ok=True)
    all_tasks = [json.loads(l) for l in open(tasks_path)]
    order = orders(all_tasks)
    n = n_runs([n_dev, n_eval])
    tasks = [t for t in eligible(all_tasks, n) if not only or t["task"] in only]
    print(f"eligible tasks: {len(eligible(all_tasks, n))}; this call: {len(tasks)}", flush=True)
    done = set()
    if os.path.exists(out):
        for l in open(out):
            r = json.loads(l)
            if not r.get("is_error"):
                done.add((r["task"], r["cond"]))
    spent = lambda: sum(json.loads(l).get("cost") or 0 for l in open(out)) if os.path.exists(out) else 0.0
    by_repo = {}
    for t in tasks:
        by_repo.setdefault(t["repo"], []).append(t)
    counts = {"built": 0, "matches_n": 0, "skipped": {}}
    shown = False
    for full, mine in by_repo.items():
        todo = [(t, c) for t in mine for c in order[t["task"]] if (t["task"], c) not in done and
                (t["task"], "skip") not in done]
        if not todo:
            continue
        if L.ts.free_gb(work) < dedup_run.MIN_FREE_GB:
            print(f"STOP: free disk {L.ts.free_gb(work):.1f} GB", flush=True)
            break
        repo_dir = os.path.join(work, "repo-" + full.replace("/", "__"))
        try:
            dedup_run_a.fetch(full, repo_dir, sorted({t["base"] for t in mine}))
            R.exclude_notes(repo_dir)
            if check:
                for t in mine:
                    wt = os.path.join(work, L.m3.re.sub(r"[^\w.-]", "_", f"{t['task']}-start"))
                    tt = {**t, "set": "M", "head": t["base"], "repo_dir": repo_dir}
                    try:
                        start, why = build_start(t, n[t["task"]], wt, repo_dir)
                        if why:
                            counts["skipped"][t["task"]] = why
                        else:
                            counts["built"] += 1
                            counts["matches_n"] += start["start_matches_n"]
                            shown_diff = L.hgit(wt, "diff", "--stat").stdout.strip().splitlines()
                            print(f"{t['task']} start ok: uses_x={start['uses_x']} added={start['added_lines']} "
                                  f"matches_n={start['start_matches_n']} git-diff-files={max(0, len(shown_diff) - 1)} "
                                  f"order={','.join(order[t['task']])}", flush=True)
                            if not shown:
                                shown = True
                                for c in CONDS:
                                    p = prompt_for(c, t)
                                    print(f"--- prompt {c}: task text ({len(t['prompt_task'])} chars) + LEAD + "
                                          f"[{comment(c, t).replace(t['x_def_path'], '<x_def_path>').replace('`' + t['x'] + '`', '`<x>`')}]"
                                          f" + footer; total {len(p)} chars", flush=True)
                    finally:
                        dedup_run.teardown(tt, wt)
                continue
            for t, cond in todo:
                if (t["task"], "skip") in done:
                    continue
                if spent() >= CAP:
                    print(f"STOP: list-price spend ${spent():.2f} >= ${CAP}", flush=True)
                    return
                wt = os.path.join(work, L.m3.re.sub(r"[^\w.-]", "_", f"{t['task']}-{cond}"))
                tt = {**t, "set": "M", "head": t["base"], "repo_dir": repo_dir}
                base_row = {"task": t["task"], "split": t["split"], "repo": full, "cond": cond, "model": dedup_run.MODEL,
                            "order": ",".join(order[t["task"]])}
                try:
                    start, why = build_start(t, n[t["task"]], wt, repo_dir)
                    if why:
                        row = {**base_row, "cond": "skip", "skipped": why, "cost": 0}
                        done.add((t["task"], "skip"))
                    else:
                        prompt = prompt_for(cond, t)
                        res = R.run_agent("N", wt, prompt, None)
                        row = {**base_row, "prompt": prompt, "start_added_lines": start["added_lines"],
                               "start_matches_n": start["start_matches_n"], "start_diff": start["diff"], **res}
                        if not res["is_error"]:
                            row.update(sixaids_score.score(wt, t["base"], t, res.get("session_id")))
                            row["zero_change"] = norm_diff(row["diff"]) == norm_diff(start["diff"])
                except Exception as e:  # a harness failure is logged and left for a rerun
                    import traceback
                    traceback.print_exc()
                    row = {**base_row, "is_error": True, "harness_error": str(e)[:300], "cost": 0}
                finally:
                    dedup_run.teardown(tt, wt)
                with open(out, "a") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(f"{t['task']} {row['cond']} err={row.get('is_error')} skipped={row.get('skipped')} "
                      f"uses_x={row.get('uses_x')} zero_change={row.get('zero_change')} cost={row.get('cost')} "
                      f"secs={row.get('secs')}", flush=True)
        finally:
            shutil.rmtree(repo_dir, ignore_errors=True)
    if check:
        print(json.dumps({"eligible": len(tasks), "start_built": counts["built"], "start_matches_n": counts["matches_n"],
                          "skipped": counts["skipped"]}), flush=True)


if __name__ == "__main__":
    main()
