"""Reuse list experiment, step 2 (REUSE-PREREGISTRATION.md "Lists", round 2 unchanged): per task, index every
function of 3+ lines in checked paths at base (all language families), embed with check C's model, take the 30
nearest to the task text, and record X's rank (Q2).

  TASKS=reuse2-tasks.jsonl OUT=reuse2 /home/user/venv-c/bin/python reuse_lists.py

Writes {OUT}-lists.csv (rank of X, sizes; in git) and {OUT}-lists.jsonl (the 30-line lists; public code
locations and names, kept out of git with the task texts). Resumable per task.
"""
import csv
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from reuse_lib import doc_line, signature  # noqa: E402
from reuse_prepare import fetch, git, repo_dir  # noqa: E402
from slopc_functions import checked, family  # noqa: E402
from slopc_run import Embedder, Store, read_blobs  # noqa: E402

N_LIST = 30
KEYS = ["repo", "pr", "base", "x", "index_functions", "x_rank", "in_10", "in_30", "in_100", "seconds", "status", "error"]


def build(t, store):
    d = repo_dir(t["repo"])
    base = fetch(d, t["base"])
    paths = [p for p in git(d, "ls-tree", "-r", "-z", "--name-only", base).split("\0") if p and checked(p) and family(p)]
    files = read_blobs(d, base, paths)
    index = []
    for p, text in files.items():
        lines = text.split("\n")
        for f in store.functions(p, text):
            index.append({**f, "path": p, "doc": doc_line(p, lines, f)})
    vecs = store.embed(index)
    q = store.embedder.encode([t["text"]])[0]
    order = np.argsort(-(vecs @ q)) if len(index) else np.zeros(0, dtype=int)
    ranks = {}
    for r, i in enumerate(order, 1):
        ranks.setdefault(index[i]["name"], r)
    best = min((ranks[x] for x in t["x"] if x in ranks), default=None)
    listed = [index[i] for i in order[:N_LIST]]
    lines_out = [f"{f['path']}:{f['start']}  {f['name']}({signature(f)})  - {f['doc']}".rstrip(" -") for f in listed]
    return {"index_functions": len(index), "x_rank": best or "", "in_10": int(bool(best) and best <= 10),
            "in_30": int(bool(best) and best <= 30), "in_100": int(bool(best) and best <= 100)}, lines_out


def main():
    tasks = [json.loads(line) for line in open(os.path.join(HERE, os.environ.get("TASKS", "reuse2-tasks.jsonl")))]
    out = os.environ.get("OUT", "reuse2")
    out_csv, out_jsonl = os.path.join(HERE, f"{out}-lists.csv"), os.path.join(HERE, f"{out}-lists.jsonl")
    done = {(r["repo"], r["pr"]) for r in csv.DictReader(open(out_csv))} if os.path.exists(out_csv) else set()
    embedder = Embedder()
    stores = {}
    for t in tasks:
        if (t["repo"], str(t["pr"])) in done:
            continue
        store = stores.setdefault(t["repo"], Store(t["repo"], embedder))
        t0 = time.time()
        row = {"repo": t["repo"], "pr": t["pr"], "base": t["base"], "x": ";".join(t["x"])}
        try:
            res, lines = build(t, store)
            row.update(res, status="ok")
            with open(out_jsonl, "a") as fh:
                fh.write(json.dumps({"repo": t["repo"], "pr": t["pr"], "list": lines}) + "\n")
        except Exception as err:  # recorded per task
            row.update(status="error", error=str(err).split("\n")[0][:200])
        store.save()
        row["seconds"] = int(time.time() - t0)
        new = not os.path.exists(out_csv)
        with open(out_csv, "a", newline="") as fh:
            w = csv.DictWriter(fh, KEYS, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow(row)
        print(t["repo"], t["pr"], row.get("status"), row.get("index_functions"), "x_rank", row.get("x_rank"), f"{row['seconds']}s",
              row.get("error", ""), flush=True)
    rows = list(csv.DictReader(open(out_csv)))
    ok = [r for r in rows if r["status"] == "ok"]
    k = sum(r["in_30"] == "1" for r in ok)
    print(f"Q2: X in the 30-list for {k} of {len(ok)} tasks ({k / max(len(ok), 1):.0%}); "
          f"top10 {sum(r['in_10'] == '1' for r in ok)}, top100 {sum(r['in_100'] == '1' for r in ok)}; "
          f"{'pass' if k >= 0.5 * len(ok) else 'STOP (under 50%)'}")


if __name__ == "__main__":
    main()
