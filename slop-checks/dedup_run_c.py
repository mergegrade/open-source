"""Line-level hint from the commented commit (dedup/LINEHINT-COMMIT-PREREGISTRATION.md): conditions V and L per task.

  python -E -s dedup_run_c.py COMMIT_TASKS.csv TASKS_A.jsonl OUT.jsonl WORK_DIR SKIPPED.jsonl [--only TASK_ID ...]
  python -E -s dedup_run_c.py --smoke TASK_ID COMMIT_TASKS.csv TASKS_A.jsonl WORK_DIR

The agent starts in a worktree at the commented commit; the outcome is measured against the base (dedup_run.measure).
Each repository is fetched at depth 1 (base and commented commits, no checkout) and deleted after its tasks.
OUT.jsonl keeps the diff and hint text and stays outside git; strip those fields before committing.
"""
import csv
import json
import os
import random
import re
import shutil
import subprocess
import sys

import dedup_run
import dedup_run_a
import line_hint

SEED = 20261218
COST_CAP = 30.0
V_TEXT = ("This working copy implements the following task. The change so far is everything that differs from commit "
          "{base} (see git diff {base}).\n\nTask: {task}\n\nReview that change. For each piece of logic it adds, check "
          "whether an existing function in this repository already does the same thing. If one exists, call it instead "
          "and remove the copy. If none fits, leave the code as it is. Make no other changes.")
W_REVIEW = ("Review that change. For each piece of logic it adds, check whether an existing function in this repository "
            "already does the same or nearly the same thing. If one does, call it instead and remove the copy, even if "
            "that needs a small wrapper, a small adjustment at the call site, or a small backward-compatible change to the "
            "existing function. Accept small behaviour differences that the task does not depend on, and list each "
            "difference you accepted in your final answer. If no existing function does nearly the same thing, leave the "
            "code as it is. Make no other changes.")  # LINEHINT-WRAP-PREREGISTRATION.md (77eae21)
WRAP_SEED = 20261219
CONDS = ["V", "L"]
CLOSING = "\n\nIf an existing function already does what some of your added lines do"


def load(csv_path, a_path):
    a = {json.loads(l)["task"]: json.loads(l) for l in open(a_path)}
    rows = [r for r in csv.DictReader(open(csv_path)) if r["status"] == "task"]
    rng, wrng = random.Random(SEED), random.Random(WRAP_SEED)
    tasks = []
    for r in rows:  # one draw per task in the file's order, so the order does not depend on which tasks are skipped
        t = a[r["task"]]
        tasks.append({"task": r["task"], "set": "C", "repo": r["repo"], "repo_dir": t["repo_dir"], "base": r["base"],
                      "commented": r["commented"], "x": [r["x"]], "hint_x_rank": r["hint_x_rank"],
                      "prompt_task": t["prompt_task"], "tree_mb": t["tree_mb"], "order": rng.sample(["V", "L"], 2),
                      "wrap_order": wrng.sample(["W", "W0"], 2)})
    return tasks


def hint_list(task):
    diff = dedup_run.sh(task["repo_dir"], "git", "diff", "--no-color", "-U0", "-M", task["base"], task["commented"]).stdout
    items = line_hint.hints(task["repo_dir"], task["base"], diff)
    msg = line_hint.message(items)
    if msg:
        assert CLOSING in msg, "line_hint.message() changed: closing paragraph not found"
        msg = msg[:msg.index(CLOSING)]
    ranks = [k for it in items for k, p in enumerate(it["picks"], 1) if p["name"] in task["x"]]
    return msg, (min(ranks) if ranks else None)


def worktree(task, work):
    wt = os.path.join(work, re.sub(r"[^\w.-]", "_", task["task"]))
    t = {**task, "head": task["commented"]}
    dedup_run.setup(t, wt)
    return wt, t


def run_task(task, done, out, work):
    msg, x_rank = hint_list(task)
    v_prompt = V_TEXT.format(base=task["base"], task=task["prompt_task"])
    w_prompt = v_prompt[:v_prompt.index("Review that change.")] + W_REVIEW
    prompts = {"V": v_prompt + "\n\n" + dedup_run.FOOTER,
               "L": v_prompt + "\n\n" + msg + "\n\n" + dedup_run.FOOTER if msg else None,
               "W": w_prompt + "\n\n" + msg + "\n\n" + dedup_run.FOOTER if msg else w_prompt + "\n\n" + dedup_run.FOOTER,
               "W0": w_prompt + "\n\n" + dedup_run.FOOTER}
    extra = {"list_empty": not msg, "list_has_x": x_rank is not None, "list_x_rank": x_rank, "order": "".join(task["order"]) if CONDS == ["V", "L"] else ",".join(task["wrap_order"]),
             "hint": msg}
    rows = {}
    for cond in (task["order"] if CONDS == ["V", "L"] else task["wrap_order"]):
        if cond in done:
            rows[cond] = done[cond]
            continue
        if cond == "L" and not msg:
            continue  # recorded from V below
        wt, t = worktree(task, work)
        try:
            res = dedup_run.agent(wt, prompts[cond])
            row = {"task": task["task"], "set": "C", "repo": task["repo"], "cond": cond, "model": dedup_run.MODEL, **res,
                   **extra}
            if not res["is_error"]:
                row.update(dedup_run.measure(wt, task["base"], t))
                if CONDS != ["V", "L"]:  # full diffs, kept outside git
                    dedup_run.sh(wt, "git", "add", "-A")
                    row["diff_vs_commented"] = dedup_run.sh(wt, "git", "diff", "--cached", "--no-color", "-U3", "-M",
                                                            task["commented"]).stdout
                    dedup_run.sh(wt, "git", "read-tree", "HEAD")
        finally:
            dedup_run.teardown(t, wt)
        rows[cond] = row
        with open(out, "a") as fh:
            fh.write(json.dumps(row) + "\n")
        print(f"{task['task']} {cond} err={row['is_error']} uses_x={row.get('uses_x')} cost={row['cost']} "
              f"secs={row['secs']} list_has_x={extra['list_has_x']}", flush=True)
    if CONDS == ["V", "L"] and not msg and "L" not in done and "V" in rows and not rows["V"]["is_error"]:
        row = {**rows["V"], "cond": "L", "cost": 0.0, "turns": 0, "secs": 0.0, "copied_from": "V"}
        with open(out, "a") as fh:
            fh.write(json.dumps(row) + "\n")
        print(f"{task['task']} L list empty: recorded as V", flush=True)


def spent(out):
    if not os.path.exists(out):
        return 0.0
    return sum(json.loads(l).get("cost") or 0 for l in open(out))


def smoke(task_id, csv_path, a_path, work):
    task = next(t for t in load(csv_path, a_path) if t["task"] == task_id)
    try:
        dedup_run_a.fetch(task["repo"], task["repo_dir"], [task["base"], task["commented"]])
        msg, rank = hint_list(task)
        print(f"{task_id}: list_x_rank={rank} expected hint_x_rank={task['hint_x_rank'] or None} "
              f"list_lines={len(msg.splitlines())}")
        return str(rank or "") == task["hint_x_rank"]
    finally:
        shutil.rmtree(task["repo_dir"], ignore_errors=True)


def main():
    if sys.argv[1] == "--smoke":
        sys.exit(0 if smoke(*sys.argv[2:6]) else 1)
    global COST_CAP, CONDS
    csv_path, a_path, out, work, skipped = sys.argv[1:6]
    if "--conds" in sys.argv:  # --conds W,W0 --cap 15 (LINEHINT-WRAP-PREREGISTRATION.md)
        CONDS = sys.argv[sys.argv.index("--conds") + 1].split(",")
    if "--cap" in sys.argv:
        COST_CAP = float(sys.argv[sys.argv.index("--cap") + 1])
    only = sys.argv[sys.argv.index("--only") + 1:] if "--only" in sys.argv else None
    os.makedirs(work, exist_ok=True)
    tasks = load(csv_path, a_path)
    if only:
        tasks = [t for t in tasks if t["task"] in only and not t["task"].startswith("--")]
    done = {}
    if os.path.exists(out):
        for l in open(out):
            r = json.loads(l)
            if not r.get("is_error"):
                done.setdefault(r["task"], {})[r["cond"]] = r
    repos = []
    for t in tasks:
        if t["repo"] not in repos:
            repos.append(t["repo"])
    for repo in repos:
        mine = [t for t in tasks if t["repo"] == repo and not all(c in done.get(t["task"], {}) for c in CONDS)]
        if not mine:
            continue
        if spent(out) >= COST_CAP:
            print(f"STOP: spent ${spent(out):.2f} >= ${COST_CAP}", flush=True)
            break
        need_gb = 1.5 * max(t["tree_mb"] for t in mine) / 1000
        if dedup_run.free_gb() < dedup_run.MIN_FREE_GB or need_gb > dedup_run.free_gb() - dedup_run.MIN_FREE_GB:
            with open(skipped, "a") as fh:
                fh.write(json.dumps({"repo": repo, "tasks": [t["task"] for t in mine], "need_gb": need_gb,
                                     "free_gb": round(dedup_run.free_gb(), 2)}) + "\n")
            print(f"SKIP {repo}: needs {need_gb:.2f} GB, free {dedup_run.free_gb():.2f} GB", flush=True)
            continue
        try:
            dedup_run_a.fetch(repo, mine[0]["repo_dir"], sorted({c for t in mine for c in (t["base"], t["commented"])}))
            for t in mine:
                if spent(out) >= COST_CAP:
                    print(f"STOP: spent ${spent(out):.2f} >= ${COST_CAP}", flush=True)
                    break
                try:
                    run_task(t, done.get(t["task"], {}), out, work)
                except Exception:  # a harness failure on one task is logged and the task left for a rerun
                    import traceback
                    traceback.print_exc()
                    print(f"HARNESS-ERROR {t['task']}", flush=True)
        except subprocess.CalledProcessError as e:
            print(f"HARNESS-ERROR fetch {repo}: {e.stderr}", flush=True)
        finally:
            shutil.rmtree(mine[0]["repo_dir"], ignore_errors=True)
            print(f"deleted {mine[0]['repo_dir']}", flush=True)


if __name__ == "__main__":
    main()
