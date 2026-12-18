"""Where X is defined at the base commit, per task (for x_file_opened in dedup_search_counts.py).

  python -E -s dedup_x_files.py COMMIT_TASKS.csv WORK_DIR OUT.json

One shallow fetch of the base commit per repository, `git grep` for a definition of X, then the fetch is deleted.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys

import dedup_run_a

# Repeated groups do not overlap (a word, then required whitespace), so matching stays linear; lines over
# MAX_LINE characters (minified code) are skipped.
MAX_LINE = 500
DEF = (r"(\b(def|function|func|fn|class)\s+{x}\b|\b(const|let|var)\s+{x}\s*=|^\s*(export\s+)?((public|private|protected|static|"
       r"async)\s+)*{x}\s*(<[^>]*>)?\([^)]*\)\s*[:{{]|^\s*([\w<>\[\],]+\s+)+{x}\s*\()")


def main():
    tasks_csv, work, out = sys.argv[1:4]
    rows = [r for r in csv.DictReader(open(tasks_csv)) if r["status"] == "task"]
    found = json.load(open(out)) if os.path.exists(out) else {}
    for r in rows:
        if not re.fullmatch(r"[A-Za-z_$][\w$]*", r["x"]) or not re.fullmatch(r"[0-9a-f]{7,40}", r["base"]):
            raise SystemExit(f"bad x or base in {r['task']}")
        if r["task"] in found:
            continue
        d = os.path.join(work, re.sub(r"[^\w.-]", "_", r["repo"]))
        try:
            dedup_run_a.fetch(r["repo"], d, [r["base"]])
            g = subprocess.run(["git", "-c", "core.fsmonitor=false", "grep", "-n", "-I", "-w", "-F", "-e", r["x"], r["base"], "--"],
                               cwd=d, capture_output=True, text=True)
            paths = []
            for line in g.stdout.splitlines():
                path, _, text = line.split(":", 3)[1:4] if line.count(":") >= 3 else (None, None, "")
                if path and len(text) <= MAX_LINE and re.search(DEF.format(x=re.escape(r["x"])), text) and "test" not in path.lower():
                    paths.append(path)
            found[r["task"]] = sorted(set(paths))
        finally:
            shutil.rmtree(d, ignore_errors=True)
        json.dump(found, open(out, "w"), indent=1)
        print(r["task"], found[r["task"]][:3], flush=True)


if __name__ == "__main__":
    main()
