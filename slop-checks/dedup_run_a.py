"""Set A of the dedup demo: fetch each repository at its task bases only (depth 1, no checkout), run its tasks with
dedup_run.py, then delete the fetch. Repositories run in the order of TASKS.jsonl.

  python -E -s dedup_run_a.py TASKS_A.jsonl OUT.jsonl WORK_DIR SKIPPED.jsonl [--only TASK_ID ...] [--limit N]

Disk rule (amendment 1): skip a repository when 1.5 x its largest base tree (GitHub trees API, `tree_mb` in the task
row) is more than the free disk minus 4 GB, and record it in SKIPPED.jsonl.
"""
import json
import os
import shutil
import subprocess
import sys

import dedup_run


def fetch(repo, repo_dir, bases):
    os.makedirs(repo_dir, exist_ok=True)
    run = lambda *a: subprocess.run(["git", *a], cwd=repo_dir, check=True, capture_output=True, text=True)
    if not os.path.exists(os.path.join(repo_dir, ".git")):
        run("init", "-q")
        run("remote", "add", "origin", f"https://github.com/{repo}.git")
    for b in bases:
        run("fetch", "-q", "--depth", "1", "--no-tags", "origin", b)


def main():
    tasks_path, out, work, skipped = sys.argv[1:5]
    only = sys.argv[sys.argv.index("--only") + 1:] if "--only" in sys.argv else None
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    tasks = [json.loads(l) for l in open(tasks_path)]
    if only:
        tasks = [t for t in tasks if t["task"] in only]
    if limit is not None:
        tasks = tasks[:limit]
    done = set()
    if os.path.exists(out):
        done = {(json.loads(l)["task"], json.loads(l)["cond"]) for l in open(out) if not json.loads(l).get("is_error")}
    repos = []
    for t in tasks:
        if t["repo"] not in repos:
            repos.append(t["repo"])
    for repo in repos:
        mine = [t for t in tasks if t["repo"] == repo and not all((t["task"], c) in done for c in "NIRH")]
        if not mine:
            continue
        need_gb = 1.5 * max(t["tree_mb"] for t in mine) / 1000
        if need_gb > dedup_run.free_gb() - dedup_run.MIN_FREE_GB:
            with open(skipped, "a") as fh:
                fh.write(json.dumps({"repo": repo, "tasks": [t["task"] for t in mine], "need_gb": need_gb,
                                     "free_gb": round(dedup_run.free_gb(), 2)}) + "\n")
            print(f"SKIP {repo}: needs {need_gb:.2f} GB, free {dedup_run.free_gb():.2f} GB", flush=True)
            continue
        repo_dir = mine[0]["repo_dir"]
        try:
            fetch(repo, repo_dir, sorted({t["head"] for t in mine}))
            subprocess.run([sys.executable, "-E", "-s", os.path.join(os.path.dirname(os.path.abspath(__file__)), "dedup_run.py"),
                            tasks_path, out, work, "--only", *[t["task"] for t in mine]], check=False)
        finally:
            shutil.rmtree(repo_dir, ignore_errors=True)
            print(f"deleted {repo_dir}", flush=True)


if __name__ == "__main__":
    main()
