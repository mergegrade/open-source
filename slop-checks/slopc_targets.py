"""Targets for check C (SLOPC-PREREGISTRATION.md).

  python3 -I slopc_targets.py dev    -> slopc-dev-targets.csv
  python3 -I slopc_targets.py eval   -> slopc-eval-targets.csv

dev: one positive per (repo, PR, commented commit) of an agreed `function` comment in development, and 2
negatives per development function-positive PR from the 1c negative pool (same repository when it has 2, else
the same language, development repositories only), random.Random(20261222), as slop1c_targets.py draws them.
eval: every 1c evaluation target that ran ok, with the head and base 1c used.
"""
import csv
import random
import sys

NEG_SEED = 20261222
KEYS = ["key", "role", "repo", "pr", "commit", "language", "head", "head_source", "base"]


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write(path, out):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, KEYS, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    print(path, len(out), sum(o["role"] == "pos" for o in out), "pos")


def dev():
    kinds = {r["comment_id"]: r["kind"] for r in rows("slopc-kinds-agreed.csv")}
    labels = [r for r in rows("slop1c-labels-agreed.csv") if r["split"] == "dev" and kinds.get(r["comment_id"]) == "function"]
    labels.sort(key=lambda r: int(r["comment_id"]))
    out, seen, order, lang = [], set(), [], {}
    for r in labels:
        k = (r["repo"], r["pr"], r["original_commit_id"])
        if k not in seen:
            seen.add(k)
            out.append({"key": f"{r['repo']}#{r['pr']}@{r['original_commit_id'][:12]}", "role": "pos", "repo": r["repo"],
                        "pr": r["pr"], "commit": r["original_commit_id"], "language": r["language"]})
        if r["key"] not in order:
            order.append(r["key"])
            lang[r["key"]] = (r["repo"], r["language"])
    pool = sorted((r for r in rows("slop1c-negpool.csv") if r["split"] == "dev"), key=lambda r: r["key"])
    rng, taken = random.Random(NEG_SEED), set()
    for key in order:
        repo, language = lang[key]
        same = [r for r in pool if r["repo"] == repo and r["key"] not in taken]
        if len(same) < 2:
            same = [r for r in pool if r["language"] == language and r["key"] not in taken]
        for r in rng.sample(same, min(2, len(same))):
            taken.add(r["key"])
            out.append({"key": r["key"], "role": "neg", "repo": r["repo"], "pr": r["pr"], "commit": "", "language": r["language"]})
    write("slopc-dev-targets.csv", out)


def evaluation():
    ran = {r["key"]: r for r in rows("slop1c-run-targets.csv")}
    out = []
    for t in rows("slop1c-targets.csv"):
        r = ran.get(t["key"])
        if r and r["status"] == "ok":
            out.append({**t, "head": r["head"], "head_source": r["head_source"], "base": r["base"]})
    write("slopc-eval-targets.csv", out)


if __name__ == "__main__":
    {"dev": dev, "eval": evaluation}[sys.argv[1]]()
