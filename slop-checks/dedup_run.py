"""Run the dedup demo (dedup/DEDUP-PREREGISTRATION.md) on the Mac: conditions N, I, R, H per task, one run at a time.

  python -E -s dedup_run.py TASKS.jsonl OUT.jsonl WORK_DIR [--only TASK_ID ...] [--limit N]

TASKS.jsonl rows need: task, set (P or A), repo_dir (a local clone that has `head`), head, path (P: file to plant)
and planted (P: its planted text), prompt_task (the task text), x (list of names).
Resumable: a (task, condition) already in OUT.jsonl with a result is skipped.
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time

from reuse_lib import calls_on_lines
from slopc_functions import checked, family
import dedup_hint

MODEL = os.environ.get("DEDUP_MODEL", "sonnet")
TIMEOUT = 15 * 60
MIN_FREE_GB = 4.0
# Read-only shell only. No `find` (-exec/-delete) and no `git grep` (-O runs a pager): the Glob and Grep tools search.
ALLOWED = ["Read", "Glob", "Grep", "Edit(./**)", "Write(./**)", "Bash(git diff:*)", "Bash(git status:*)", "Bash(git log:*)", "Bash(git show:*)",
           "Bash(ls:*)", "Bash(cat:*)", "Bash(head:*)", "Bash(tail:*)", "Bash(grep:*)", "Bash(wc:*)"]
# Edits only inside the working copy; no git flag that writes a file or runs an external diff program.
DENIED = ["Bash(git * --output*)", "Bash(git * --ext-diff*)", "Bash(git * --textconv*)",
          "Edit(./.git)", "Write(./.git)", "Edit(./.git/**)", "Write(./.git/**)", "Edit(**/.gitattributes)", "Write(**/.gitattributes)",
          "Edit(**/.gitconfig)", "Write(**/.gitconfig)"]
# git run by the agent ignores system and user config and pages with cat
AGENT_ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_PAGER": "cat",
             "PAGER": "cat"}
AGENT_ENV.pop("GIT_EXTERNAL_DIFF", None)
BASE_CMD = ["claude", "-p", "--model", MODEL, "--output-format", "json", "--setting-sources", "", "--strict-mcp-config",
            "--disable-slash-commands", "--permission-mode", "acceptEdits",
            "--tools", "Read", "Glob", "Grep", "Edit", "Write", "Bash", "--allowedTools", *ALLOWED, "--disallowedTools", *DENIED]

FOOTER = ("This run is unattended: nobody will answer questions. Make the change in this working copy. Do not install "
          "dependencies, run package managers or builds, or use the network; you may read and search files and use git "
          "read-only commands. Stop when the change is done.")
INSTRUCT = ("Before writing new logic, search this repository for an existing function that already does it, and call "
            "that function instead of re-implementing it.")
REVIEW = ("Review the change you just made (git diff). For each piece of logic you added, search the repository for an "
          "existing function that already does the same thing. If one exists, call it instead and remove your copy. If "
          "none fits, leave your code as it is. Make no other changes.")


def sh(d, *args, check=True, data=None):
    args = list(args)
    if args and args[0] == "git":  # the harness's own git ignores hooks, fsmonitor and external diff from the repo
        if len(args) > 1 and args[1] == "diff":
            args[2:2] = ["--no-ext-diff", "--no-textconv"]
        args[1:1] = ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-c", "core.attributesFile=/dev/null"]
    return subprocess.run(args, cwd=d, capture_output=True, text=True, check=check, input=data)


def free_gb():
    st = os.statvfs(os.path.expanduser("~"))
    return st.f_bavail * st.f_frsize / 1e9


def agent(cwd, prompt, resume=None):
    cmd = BASE_CMD + (["--resume", resume, "--fork-session"] if resume else [])
    t0 = time.time()
    try:
        out = subprocess.run(cmd, cwd=cwd, input=prompt, capture_output=True, text=True, timeout=TIMEOUT, env=AGENT_ENV)
        stdout, err, timed_out = out.stdout, out.stderr, False
    except subprocess.TimeoutExpired as e:
        stdout, err, timed_out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout", True
    secs = round(time.time() - t0, 1)
    try:
        d = json.loads(stdout)
    except ValueError:
        d = {}
    return {"session_id": d.get("session_id"), "is_error": bool(d.get("is_error", True)) or timed_out,
            "timed_out": timed_out, "cost": d.get("total_cost_usd"), "turns": d.get("num_turns"), "secs": secs,
            "result": (d.get("result") or "")[:1500], "stderr": err[-500:]}


def snapshot(wt):
    """Tree of the working copy (tracked and untracked files), without touching HEAD."""
    check_gitfile(wt)
    sh(wt, "git", "add", "-A")
    tree = sh(wt, "git", "write-tree").stdout.strip()
    sh(wt, "git", "read-tree", "HEAD")
    return tree


def restore(wt, tree):
    check_gitfile(wt)
    sh(wt, "git", "reset", "-q", "--hard", "HEAD")
    sh(wt, "git", "clean", "-fdq")
    sh(wt, "git", "read-tree", tree)
    sh(wt, "git", "checkout-index", "-a", "-f")
    sh(wt, "git", "read-tree", "HEAD")
    # files in the tree but not in HEAD are now untracked working files, as the agent left them


GITFILES = {}


def check_gitfile(wt):
    """The worktree's .git file must still point where setup() left it before the harness runs git there."""
    with open(os.path.join(wt, ".git"), encoding="utf8") as fh:
        if fh.read() != GITFILES[os.path.realpath(wt)]:
            raise RuntimeError(f"{wt}/.git changed during the run; refusing to run git there")


def measure(wt, base, task):
    """Uses X (calls on added lines of checked source files), added lines, files changed, still-unimplemented."""
    check_gitfile(wt)
    sh(wt, "git", "add", "-A")
    diff = sh(wt, "git", "diff", "--cached", "--no-color", "-U0", "-M", base).stdout
    sh(wt, "git", "read-tree", "HEAD")
    added, path, files = {}, None, set()
    for line in diff.split("\n"):
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
            if path:
                files.add(path)
        elif line.startswith("@@") and path:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            s, n = int(m.group(1)), int(m.group(2) or 1)
            added.setdefault(path, set()).update(range(s, s + n))
    calls = set()
    n_added = 0
    for p, lines in added.items():
        if not (checked(p) and family(p)):
            continue
        n_added += len(lines)
        try:
            text = open(os.path.join(wt, p), encoding="utf8", errors="replace").read()
        except OSError:
            continue
        calls |= calls_on_lines(p, text, lines)
    xs = task["x"] if isinstance(task["x"], list) else [task["x"]]
    unimpl = None
    if task["set"] == "P":
        try:
            unimpl = 'throw new Error("not implemented")' in open(os.path.join(wt, task["path"]), encoding="utf8").read()
        except OSError:
            unimpl = True
    return {"uses_x": any(x in calls for x in xs), "added_lines": n_added, "files": sorted(files),
            "still_unimplemented": unimpl, "diff": diff[:20000]}


def setup(task, wt):
    if os.path.exists(wt):
        sh(task["repo_dir"], "git", "worktree", "remove", "--force", wt, check=False)
        shutil.rmtree(wt, ignore_errors=True)
    sh(task["repo_dir"], "git", "worktree", "add", "-q", "--detach", wt, task["head"])
    with open(os.path.join(wt, ".git"), encoding="utf8") as fh:
        GITFILES[os.path.realpath(wt)] = fh.read()
    if task["set"] == "P":
        target = os.path.join(wt, task["path"])
        real_wt = os.path.realpath(wt)
        if os.path.islink(target) or not os.path.realpath(target).startswith(real_wt + os.sep):
            raise RuntimeError(f"refusing to plant outside the worktree or through a symlink: {task['path']}")
        fd = os.open(target, os.O_WRONLY | os.O_TRUNC | os.O_NOFOLLOW)
        with os.fdopen(fd, "w", encoding="utf8") as fh:
            fh.write(task["planted"])
        sh(wt, "git", "-c", "user.name=plant", "-c", "user.email=plant@example.invalid", "commit", "-qam", "plant")
    return sh(wt, "git", "rev-parse", "HEAD").stdout.strip()


def teardown(task, wt):
    sh(task["repo_dir"], "git", "worktree", "remove", "--force", wt, check=False)
    shutil.rmtree(wt, ignore_errors=True)
    sh(task["repo_dir"], "git", "worktree", "prune", check=False)


def run_task(task, done, out, work):
    wt = os.path.join(work, re.sub(r"[^\w.-]", "_", task["task"]))
    base = setup(task, wt)
    prompt_n = task["prompt_task"] + "\n\n" + FOOTER

    def record(cond, res, extra=None):
        row = {"task": task["task"], "set": task["set"], "repo": task["repo"], "cond": cond, "model": MODEL, **res,
               **(extra or {})}
        if not res["is_error"]:
            row.update(measure(wt, base, task))
        with open(out, "a") as fh:
            fh.write(json.dumps(row) + "\n")
        print(f"{task['task']} {cond} err={res['is_error']} uses_x={row.get('uses_x')} cost={res['cost']} "
              f"secs={res['secs']}", flush=True)
        return row

    # main() only passes N as done when R and H are done too, so N runs here whenever R or H still has to run
    n_tree = None
    if "N" not in done:
        n = record("N", agent(wt, prompt_n))
        if not n["is_error"] and n.get("session_id"):
            n_tree = snapshot(wt)
    if n_tree:
        for cond in ("R", "H"):
            if cond in done:
                continue
            restore(wt, n_tree)
            if cond == "R":
                rec = record("R", agent(wt, REVIEW + "\n\n" + FOOTER, resume=n["session_id"]))
            else:
                msg = dedup_hint.message(dedup_hint.hints(wt, base))
                if not msg:
                    rec = record("H", {"session_id": None, "is_error": False, "timed_out": False, "cost": 0.0, "turns": 0,
                                       "secs": 0.0, "result": "", "stderr": ""}, {"hint": "", "hint_empty": True})
                else:
                    rec = record("H", agent(wt, msg + "\n\n" + FOOTER, resume=n["session_id"]), {"hint": msg})
    if "I" not in done:
        sh(wt, "git", "reset", "-q", "--hard", "HEAD")
        sh(wt, "git", "clean", "-fdq")
        record("I", agent(wt, task["prompt_task"] + "\n\n" + INSTRUCT + "\n\n" + FOOTER))
    teardown(task, wt)


def main():
    tasks_path, out, work = sys.argv[1:4]
    only = sys.argv[sys.argv.index("--only") + 1:] if "--only" in sys.argv else None
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    os.makedirs(work, exist_ok=True)
    tasks = [json.loads(l) for l in open(tasks_path)]
    if only:
        tasks = [t for t in tasks if t["task"] in only]
    done = {}
    if os.path.exists(out):
        for l in open(out):
            r = json.loads(l)
            if not r.get("is_error"):
                done.setdefault(r["task"], {})[r["cond"]] = r
    n_run = 0
    for t in tasks:
        d = done.get(t["task"], {})
        if all(c in d for c in "NIRH"):
            continue
        if not all(c in d for c in "NRH"):
            d = {k: v for k, v in d.items() if k == "I"}  # R and H fork from N's session and state: rerun all three
        if free_gb() < MIN_FREE_GB:
            print(f"STOP: free disk {free_gb():.1f} GB < {MIN_FREE_GB}", flush=True)
            break
        if limit is not None and n_run >= limit:
            break
        try:
            run_task(t, d, out, work)
        except Exception:  # a harness failure on one task is logged and the task left for a rerun
            import traceback
            traceback.print_exc()
            print(f"HARNESS-ERROR {t['task']}", flush=True)
            teardown(t, os.path.join(work, re.sub(r"[^\w.-]", "_", t["task"])))
        n_run += 1


if __name__ == "__main__":
    main()
