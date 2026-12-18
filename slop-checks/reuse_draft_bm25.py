"""Same draft-query check as reuse_draft_check.py, but with BM25 over identifier words instead of an embedding
model (so it can run where torch is not installed). Writes reuse2-draft-bm25.csv.

  python3 reuse_draft_bm25.py   (needs tree-sitter via slopc_functions; run with /home/user/venv-c/bin/python)
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import json  # noqa: E402

from dedup_hint import BM25, words  # noqa: E402
from reuse_draft_check import commented_of, draft_functions  # noqa: E402
from reuse_prepare import fetch, git, repo_dir  # noqa: E402
from slopc_functions import checked, family  # noqa: E402
from slopc_run import Store, read_blobs  # noqa: E402

class NoEmbed:
    def encode(self, texts):
        raise RuntimeError("not used")


def run(t, commented, store):
    d = repo_dir(t["repo"])
    base = fetch(d, t["base"])
    commented = fetch(d, commented)
    paths = [p for p in git(d, "ls-tree", "-r", "-z", "--name-only", base).split("\0") if p and checked(p) and family(p)]
    index = []
    for p, text in read_blobs(d, base, paths).items():
        index.extend({**f, "path": p} for f in store.functions(p, text))
    new = draft_functions(d, base, commented, store)
    bm = BM25([words(f["text"]) for f in index])
    best = None
    for f in new:
        sc = bm.scores(words(f["text"]))
        order = sorted(range(len(index)), key=lambda i: -sc[i])
        r = 0
        for i in order:
            g = index[i]
            if g["path"] == f["path"] and g["name"] == f["name"]:
                continue
            r += 1
            if g["name"] in t["x"]:
                best = r if best is None else min(best, r)
                break
    return best, len(new)


def main():
    tasks = [json.loads(line) for line in open(os.path.join(HERE, "reuse2-tasks.jsonl"))]
    com = commented_of(os.path.join(HERE, "reuse2-tasks.csv"), os.path.join(HERE, "reuse-source/reuse2-commits.csv"))
    rows = []
    for t in tasks:
        best, n = run(t, com[(t["repo"], str(t["pr"]))], Store(t["repo"], NoEmbed()))
        rows.append({"repo": t["repo"], "pr": t["pr"], "x": ";".join(t["x"]), "draft_functions": n, "x_rank": best or ""})
        print(t["repo"], t["pr"], n, best, flush=True)
    with open(os.path.join(HERE, "reuse2-draft-bm25.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for k in (3, 5, 10):
        print(f"bm25 top{k}: {sum(1 for r in rows if r['x_rank'] and r['x_rank'] <= k)} of {len(rows)}")


if __name__ == "__main__":
    main()
