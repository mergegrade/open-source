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

DEF = r"(def|function|func|fn|class|const|let|var|static|public|private|protected|export)\b[^\n]*\b{x}\b\s*[(=<:]|\b{x}\s*\("


def main():
    tasks_csv, work, out = sys.argv[1:4]
    rows = [r for r in csv.DictReader(open(tasks_csv)) if r["status"] == "task"]
    found = json.load(open(out)) if os.path.exists(out) else {}
    for r in rows:
        if r["task"] in found:
            continue
        d = os.path.join(work, re.sub(r"[^\w.-]", "_", r["repo"]))
        try:
            dedup_run_a.fetch(r["repo"], d, [r["base"]])
            g = subprocess.run(["git", "-c", "core.fsmonitor=false", "grep", "-n", "-E", "-I",
                                r"(def|function|func|fn|class|const|let|var|public|private|protected|static|export)[^\n]*\b"
                                + re.escape(r["x"]) + r"\b", r["base"]], cwd=d, capture_output=True, text=True)
            paths = []
            for line in g.stdout.splitlines():
                path, _, text = line.split(":", 3)[1:4] if line.count(":") >= 3 else (None, None, "")
                if path and re.search(DEF.format(x=re.escape(r["x"])), text) and "test" not in path.lower():
                    paths.append(path)
            found[r["task"]] = sorted(set(paths))
        finally:
            shutil.rmtree(d, ignore_errors=True)
        json.dump(found, open(out, "w"), indent=1)
        print(r["task"], found[r["task"]][:3], flush=True)


if __name__ == "__main__":
    main()
