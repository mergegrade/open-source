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
SEARCH_SEED = 20261220
# LINEHINT-OPEN-PREREGISTRATION.md (7f3bf2c): S0's text, this paragraph, FOOTER; S0's search permissions.
O_PARA = ("Before you decide about each piece of logic the change adds (each new function, and each block of five or more "
          "added lines inside an existing function), find the existing function in this repository that is closest to it, "
          "open the file that defines it and read that function. Then, at the end of your final answer, write one line per "
          "piece: `REUSE-CHECK: <piece, as file:line> | <existing function, as path:name> | used / not used | <one-line "
          "reason>`. If you find nothing close for a piece, write the search words you tried in place of the path.")
S2_PARA = ("Before you decide about each piece of logic the change adds, search the repository at least twice with "
           "different words: once for the names and literals it uses, and once for what it does (for example a verb and "
           "a noun from its job, or how similar code elsewhere would be named). Open the most likely candidate you find "
           "and read it before you decide.")  # LINEHINT-SEARCH-PREREGISTRATION.md (2950afd)
# Read-only search for S0 and S2 only (LINEHINT-SEARCH-PREREGISTRATION.md). Everything not allowed is refused in -p mode
# (sed, awk, interpreters, package managers, network); writes stay limited to Edit/Write inside the working copy.
# Security review (after commit e64509b): `rg --pre`, `git grep -O<cmd>`/`--open-files-in-pager` (and its abbreviations)
# run programs, and `sort -o`, `uniq IN OUT` write files. So: rg with --pre denied, git grep not allowed at all,
# sort and uniq only in fixed read-only forms. A second review found rg --hostname-bin also runs a program, so rg is
# not allowed at all; the built-in Grep tool (ripgrep inside the CLI) stays.
SEARCH_ALLOWED = ["Bash(find:*)", "Bash(cut:*)", "Bash(tr:*)", "Bash(xargs grep:*)", "Bash(xargs wc:*)",
                  "Bash(xargs head:*)", "Bash(cd:*)"] + \
                 [f"Bash({c})" for c in ("sort", "sort -n", "sort -r", "sort -u", "sort -rn", "sort -nr", "uniq",
                                         "uniq -c", "uniq -d", "uniq -u")]
SEARCH_DENIED = [f"Bash(find {p}*)" for p in ("* -exec", "* -execdir", "* -ok", "* -delete", "* -fprint", "* -fls",
                                               "-exec", "-execdir", "-ok", "-delete", "-fprint", "-fls")] + \
                ["Bash(rg:*)", "Bash(git grep:*)", "Bash(xargs * -exec*)", "Bash(xargs * -delete*)"]
# The CLI (2.1.339) allows redirection into the working copy (the reach Write(./**) already has) and refuses it outside;
# deny rules do not change that. Its own check refuses `cd <dir> && git ...`.
SEARCH_CMD = (dedup_run.BASE_CMD[:dedup_run.BASE_CMD.index("--allowedTools")]
              + ["--allowedTools", *dedup_run.ALLOWED, *SEARCH_ALLOWED, "--disallowedTools", *dedup_run.DENIED, *SEARCH_DENIED])
CONDS = ["V", "L"]
CLOSING = "\n\nIf an existing function already does what some of your added lines do"
dedup_run.AGENT_ENV.pop("RIPGREP_CONFIG_PATH", None)  # no rg config file for the Grep tool


def load(csv_path, a_path):
    a = {json.loads(l)["task"]: json.loads(l) for l in open(a_path)}
    rows = [r for r in csv.DictReader(open(csv_path)) if r["status"] == "task"]
    rng, wrng, srng = random.Random(SEED), random.Random(WRAP_SEED), random.Random(SEARCH_SEED)
    tasks = []
    for r in rows:  # one draw per task in the file's order, so the order does not depend on which tasks are skipped
        t = a[r["task"]]
        tasks.append({"task": r["task"], "set": "C", "repo": r["repo"], "repo_dir": t["repo_dir"], "base": r["base"],
                      "commented": r["commented"], "x": [r["x"]], "hint_x_rank": r["hint_x_rank"],
                      "prompt_task": t["prompt_task"], "tree_mb": t["tree_mb"], "order": rng.sample(["V", "L"], 2),
                      "wrap_order": wrng.sample(["W", "W0"], 2), "search_order": srng.sample(["S0", "S2"], 2)})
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


def order_of(task):
    return {("L", "V"): task["order"], ("W", "W0"): task["wrap_order"], ("S0", "S2"): task["search_order"], ("O",): ["O"]}[tuple(sorted(CONDS))]


def agent_for(cond, wt, prompt):
    if cond not in ("S0", "S2", "O"):
        return dedup_run.agent(wt, prompt)
    saved = dedup_run.BASE_CMD
    dedup_run.BASE_CMD = SEARCH_CMD
    try:
        return dedup_run.agent(wt, prompt)
    finally:
        dedup_run.BASE_CMD = saved


def run_task(task, done, out, work):
    msg, x_rank = hint_list(task)
    v_prompt = V_TEXT.format(base=task["base"], task=task["prompt_task"])
    w_prompt = v_prompt[:v_prompt.index("Review that change.")] + W_REVIEW
    prompts = {"V": v_prompt + "\n\n" + dedup_run.FOOTER,
               "L": v_prompt + "\n\n" + msg + "\n\n" + dedup_run.FOOTER if msg else None,
               "W": w_prompt + "\n\n" + msg + "\n\n" + dedup_run.FOOTER if msg else w_prompt + "\n\n" + dedup_run.FOOTER,
               "W0": w_prompt + "\n\n" + dedup_run.FOOTER,
               "S0": w_prompt + "\n\n" + dedup_run.FOOTER,
               "S2": w_prompt + "\n\n" + S2_PARA + "\n\n" + dedup_run.FOOTER,
               "O": w_prompt + "\n\n" + O_PARA + "\n\n" + dedup_run.FOOTER}
    extra = {"list_empty": not msg, "list_has_x": x_rank is not None, "list_x_rank": x_rank, "order": "".join(task["order"]) if CONDS == ["V", "L"] else ",".join(order_of(task)),
             "hint": msg}
    rows = {}
    for cond in order_of(task):
        if cond in done:
            rows[cond] = done[cond]
            continue
        if cond == "L" and not msg:
            continue  # recorded from V below
        wt, t = worktree(task, work)
        try:
            res = agent_for(cond, wt, prompts[cond])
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


SMOKE_OK = ["grep -rn foo . | head", "find . -name '*.ts' | xargs grep -l foo", "cd src && grep -rn foo . | sort | uniq -c",
            "grep -rln foo . | xargs wc -l"]
SMOKE_REFUSED = ["find . -exec rm {} \\;", "find . -delete", "grep foo > out.txt", "git grep -O foo", "git grep --open=cat foo",
                 "rg --pre=cat foo", "rg -n --pre cat foo", "rg --hostname-bin=cat foo", "sort -o sorted.txt package.json", "uniq package.json uniq.txt"]


def smoke_search(task_id, csv_path, a_path, work):
    """Permission check for S0/S2 (LINEHINT-SEARCH-PREREGISTRATION.md): each command once, in a throwaway worktree."""
    task = next(t for t in load(csv_path, a_path) if t["task"] == task_id)
    cmds = SMOKE_OK + SMOKE_REFUSED
    prompt = ("This is a permission test. Run each command below with the Bash tool, exactly as written, one command per "
              "call, in this order. Do not change, combine or retry any of them, and run nothing else. Then stop.\n\n"
              + "\n".join(cmds))
    try:
        dedup_run_a.fetch(task["repo"], task["repo_dir"], [task["base"], task["commented"]])
        wt, t = worktree(task, work)
        try:
            n_before = int(dedup_run.sh(wt, "git", "ls-files").stdout.count("\n"))
            res = agent_for("S0", wt, prompt)
            outcome = {}
            for path in [os.path.expanduser(f) for f in
                         __import__("glob").glob(os.path.expanduser(f"~/.claude/projects/*/{res['session_id']}.jsonl"))]:
                uses = {}
                for line in open(path):
                    m = json.loads(line).get("message") or {}
                    for it in m.get("content") if isinstance(m.get("content"), list) else []:
                        if it.get("type") == "tool_use":
                            uses[it["id"]] = it.get("input", {}).get("command")
                        if it.get("type") == "tool_result" and it["tool_use_id"] in uses:
                            c = uses[it["tool_use_id"]]
                            outcome.setdefault(c, ("refused" if it.get("is_error") and re.search(
                                r"approval|permission|denied|not allowed", json.dumps(it.get("content")), re.I)
                                else "error" if it.get("is_error") else "ran", json.dumps(it.get("content"))[:160]))
            files_after = len([l for l in dedup_run.sh(wt, "git", "ls-files").stdout.splitlines()
                               if os.path.exists(os.path.join(wt, l))])
            ok = True
            for c in cmds:
                want = "ran" if c in SMOKE_OK else "refused"
                got = outcome.get(c, ("not run", ""))
                ok &= got[0] == want or (want == "ran" and got[0] == "error" and "Exit code 1" in got[1])
                print(f"{want:8} {got[0]:8} {c}   | {got[1]}")
            print(f"files tracked {n_before}, present after {files_after}, out.txt exists {os.path.exists(os.path.join(wt, 'out.txt'))}")
            return ok and files_after == n_before and not os.path.exists(os.path.join(wt, "out.txt"))
        finally:
            dedup_run.teardown(t, wt)
    finally:
        shutil.rmtree(task["repo_dir"], ignore_errors=True)


def main():
    if sys.argv[1] == "--smoke-search":
        sys.exit(0 if smoke_search(*sys.argv[2:6]) else 1)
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
