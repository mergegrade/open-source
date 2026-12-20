"""TASKSOURCE-PLAN.md Amendment 4: continue the Amendment 3 M count in more repositories.

  python -E -s -u tasksource_m4.py RUN_STATE WORK M3_STATE M4_STATE PREFIX [--hours 12]

- Repositories: the M repositories (repos.json "m") not yet tried in M3_STATE, in rank order, then 12 more from the same
  300 at ranks 4, 10, 16, ... (every sixth from rank 4), the first 12 that are not repositories of the 22 AIDev tasks
  (dedup/commit-tasks.csv). Repositories that timed out under Amendment 3 are not retried.
- Each repository runs in its own child process (its own process group) that is killed at 30 minutes; it is then
  recorded as timed out and its partial count is not used. Its clone is deleted after it, killed or not.
- Overall stop at 12 hours (--until keeps the first run's stop time on a resume). The 4 GB disk guard: before a
  repository the run stops if under 4 GB; a repository whose fetch meets the guard (the child exits with code 3) is
  recorded as skipped_disk, its partial count unused, its clone deleted, and the run goes on.
- After each repository: PREFIX-m4.csv and PREFIX-m4-repos.csv, the same columns as the Amendment 3 files.
Counting rules are tasksource_m3.count_repo, unchanged.
"""
import csv
import json
import os
import shutil
import signal
import subprocess
import sys
import time

import tasksource as ts
import tasksource_m3 as m3

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_SECONDS = 30 * 60
EXTRA, EXTRA_FROM, EXTRA_EVERY = 12, 4, 6
DISK_EXIT = 3


def one(full, work, out):
    """Child: count one repository and write its state file."""
    gh = ts.GH(print)
    repo = ts.Repo(work, full)
    try:
        s, rows = m3.count_repo(gh, full, repo, lambda m: print(m, flush=True))
    except SystemExit as e:
        print(f"stopped: {e}", flush=True)
        sys.exit(DISK_EXIT)
    finally:
        repo.close()
    s.update(calls=gh.calls, rows=rows, clean_capped=sum(r["counted_in_cap"] for r in rows))
    tmp = out + ".tmp"
    json.dump(s, open(tmp, "w"))
    os.replace(tmp, out)


def order(run_state, m3_state):
    repos = json.load(open(os.path.join(run_state, "repos.json")))
    tried = {f[:-5].replace("__", "/", 1) for f in os.listdir(m3_state) if f.endswith(".json")}
    aidev = {r["repo"] for r in csv.DictReader(open(os.path.join(HERE, "dedup/commit-tasks.csv")))}
    first = [(r["rank"], r["repo"]) for r in sorted(repos, key=lambda r: r["rank"]) if r["m"] and r["repo"] not in tried]
    extra = [(r["rank"], r["repo"]) for r in sorted(repos, key=lambda r: r["rank"])
             if (r["rank"] - EXTRA_FROM) % EXTRA_EVERY == 0 and r["rank"] >= EXTRA_FROM and r["repo"] not in aidev][:EXTRA]
    return first + extra


def main():
    if sys.argv[1] == "--one":
        return one(*sys.argv[2:5])
    run_state, work, m3_state, m4_state, prefix = sys.argv[1:6]
    hours = float(sys.argv[sys.argv.index("--hours") + 1]) if "--hours" in sys.argv else 12.0
    # --until EPOCH: the overall stop of a resumed run stays at the first run's start plus 12 hours
    until = float(sys.argv[sys.argv.index("--until") + 1]) if "--until" in sys.argv else None
    os.makedirs(m4_state, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    todo = order(run_state, m3_state)
    print(f"{len(todo)} repositories: " + ", ".join(f"{k}:{r}" for k, r in todo), flush=True)
    t0, stop = time.time(), False
    if until is not None:
        t0, hours = until - 12 * 3600, 12.0
    for rank, full in todo:
        out = os.path.join(m4_state, full.replace("/", "__") + ".json")
        if os.path.exists(out):
            continue
        left = hours * 3600 - (time.time() - t0)
        if left <= 0:
            print(f"overall stop after {hours} hours", flush=True)
            break
        if ts.free_gb(work) < ts.MIN_FREE_GB:
            print(f"stopped: disk guard {ts.free_gb(work):.1f} GB free", flush=True)
            break
        r0 = time.time()
        p = subprocess.Popen([sys.executable, "-E", "-s", "-u", os.path.abspath(__file__), "--one", full, work, out],
                             start_new_session=True)
        try:
            code = p.wait(timeout=min(REPO_SECONDS, left))
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            code = None
        shutil.rmtree(os.path.join(work, full.replace("/", "__")), ignore_errors=True)
        minutes = round((time.time() - r0) / 60, 1)
        if code == DISK_EXIT:
            # coordinator, 2026-12-20: the repository is skipped (partial count unused) and the run goes on
            s = {"repo": full, "status": "skipped_disk", "rows": []}
            print(f"{full}: skipped by the disk guard after {minutes} minutes", flush=True)
        elif code is None or code != 0 or not os.path.exists(out):
            killed_by_overall = code is None and time.time() - t0 >= hours * 3600
            s = {"repo": full, "status": "timed_out" if code is None else "error", "rows": []}
            print(f"{full}: {'timed out' if code is None else f'error (exit {code})'} after {minutes} minutes", flush=True)
            if killed_by_overall:
                print(f"overall stop after {hours} hours (repository cut short)", flush=True)
                stop = True
        else:
            s = json.load(open(out))
        s.update(rank=rank, minutes=minutes)
        json.dump(s, open(out, "w"))
        m3.write(m4_state, todo, prefix + "-m4tmp")
        for a, b in (("-m4tmp-m3.csv", "-m4.csv"), ("-m4tmp-m3-repos.csv", "-m4-repos.csv")):
            os.replace(prefix + a, prefix + b)
        if stop:
            break
    print(json.dumps({"hours": round((time.time() - t0) / 3600, 2)}), flush=True)


if __name__ == "__main__":
    main()
