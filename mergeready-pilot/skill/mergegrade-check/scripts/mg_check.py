#!/usr/bin/env python3
"""Send the files changed since the task's start commit to the MergeGrade scoring proxy and print
its answer (gate result, scores, fix prompt). Usage: python3 mg_check.py [round label]"""
import json, os, subprocess, sys, urllib.request

URL = os.environ.get("MG_PROXY_URL", "http://host.docker.internal:8787/check")
START = "/tmp/.mergegrade-start"


def git(*args, check=True):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=check).stdout


def start_commit():
    # The first check records HEAD; the task starts clean, so that is the start commit.
    if not os.path.exists(START):
        with open(START, "w") as f:
            f.write(git("rev-parse", "HEAD").strip())
    with open(START) as f:
        return f.read().strip()


def changed(base):
    tracked = git("diff", "--name-only", "--diff-filter=AM", base).split()
    untracked = git("ls-files", "--others", "--exclude-standard").split()
    return sorted(set(tracked) | set(untracked))


def main():
    os.chdir(git("rev-parse", "--show-toplevel").strip())
    base = start_commit()
    files = []
    for path in changed(base):
        try:
            with open(path, encoding="utf-8") as f:
                source = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        old = subprocess.run(["git", "show", f"{base}:{path}"], capture_output=True, text=True)
        files.append({"path": path, "source": source, "base": old.stdout if old.returncode == 0 else None})
    label = " ".join(sys.argv[1:])[:80]
    req = urllib.request.Request(URL, data=json.dumps({"files": files, "label": label}).encode(), headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as res:
            print(res.read().decode())
    except Exception as err:  # the check is advisory: report and let the agent finish
        print(f"MergeGrade check unavailable ({err}); finish without it.")


if __name__ == "__main__":
    main()
