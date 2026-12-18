"""Draft-query check (no agent): for each round-2 task, take the functions the agent's commented commit added or
changed (its draft, the code the maintainer said should call X), embed each, and rank base functions by cosine.
Records X's best rank over the draft's functions: if X ranks high here, a post-write hint can reach X where a
task-text list could not (REUSE-STEP2-STOP.md).

  HF_HUB_DISABLE_XET=1 /home/user/venv-c/bin/python reuse_draft_check.py
"""
import csv
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from reuse_prepare import fetch, git, repo_dir  # noqa: E402
from slopc_functions import checked, family  # noqa: E402
from slopc_run import Embedder, Store, added_lines, read_blobs  # noqa: E402

KEYS = ["repo", "pr", "x", "draft_functions", "index_functions", "x_rank", "per_fn_rank", "in_3", "in_5", "in_10",
        "seconds", "status", "error"]


def commented_of(tasks_csv, commits_csv):
    by_comment = {r["comment_id"]: r["commented"] for r in csv.DictReader(open(commits_csv))}
    out = {}
    for r in csv.DictReader(open(tasks_csv)):
        for c in r["comments"].split(";"):
            if c in by_comment:
                out.setdefault((r["repo"], r["pr"]), by_comment[c])
    return out


def draft_functions(d, base, commented, store):
    added = {p: s for p, s in added_lines(git(d, "diff", "--no-color", "-U0", "-M", base, commented)).items()
             if checked(p) and family(p)}
    files = read_blobs(d, commented, sorted(added))
    out = []
    for p, text in files.items():
        for f in store.functions(p, text):
            if any(f["start"] <= ln <= f["end"] for ln in added[p]):
                out.append({**f, "path": p})
    return out


def run(t, commented, store):
    d = repo_dir(t["repo"])
    base = fetch(d, t["base"])
    commented = fetch(d, commented)
    paths = [p for p in git(d, "ls-tree", "-r", "-z", "--name-only", base).split("\0") if p and checked(p) and family(p)]
    index = []
    for p, text in read_blobs(d, base, paths).items():
        index.extend({**f, "path": p} for f in store.functions(p, text))
    new = draft_functions(d, base, commented, store)
    if not new:
        return {"draft_functions": 0, "index_functions": len(index), "status": "no_draft_functions"}
    vecs, nvecs = store.embed(index), store.embed(new)
    best, per = None, []
    for f, v in zip(new, nvecs):
        order = np.argsort(-(vecs @ v))
        r = 0
        for i in order:
            g = index[i]
            if g["path"] == f["path"] and g["name"] == f["name"]:
                continue  # the draft's own earlier version of this function
            r += 1
            if g["name"] in t["x"]:
                per.append(r)
                best = r if best is None else min(best, r)
                break
    return {"draft_functions": len(new), "index_functions": len(index), "x_rank": best or "",
            "per_fn_rank": "|".join(map(str, sorted(per)[:5])),
            "in_3": int(bool(best) and best <= 3), "in_5": int(bool(best) and best <= 5),
            "in_10": int(bool(best) and best <= 10), "status": "ok"}


def main():
    tasks = [json.loads(line) for line in open(os.path.join(HERE, "reuse2-tasks.jsonl"))]
    com = commented_of(os.path.join(HERE, "reuse2-tasks.csv"), os.path.join(HERE, "reuse-source/reuse2-commits.csv"))
    out_csv = os.path.join(HERE, "reuse2-draft-check.csv")
    done = {(r["repo"], r["pr"]) for r in csv.DictReader(open(out_csv))} if os.path.exists(out_csv) else set()
    embedder, stores = Embedder(), {}
    for t in tasks:
        key = (t["repo"], str(t["pr"]))
        if key in done:
            continue
        store = stores.setdefault(t["repo"], Store(t["repo"], embedder))
        t0 = time.time()
        row = {"repo": t["repo"], "pr": t["pr"], "x": ";".join(t["x"])}
        try:
            row.update(run(t, com[key], store))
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
        print(key, row.get("status"), row.get("draft_functions"), "x_rank", row.get("x_rank"), f"{row['seconds']}s", row.get("error", ""), flush=True)
    ok = [r for r in csv.DictReader(open(out_csv)) if r["status"] == "ok"]
    print(f"draft query: X in top3 {sum(r['in_3'] == '1' for r in ok)}, top5 {sum(r['in_5'] == '1' for r in ok)}, "
          f"top10 {sum(r['in_10'] == '1' for r in ok)} of {len(ok)} tasks with draft functions")


if __name__ == "__main__":
    main()
