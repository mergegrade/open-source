"""Stage 1 of the line-level reuse hint (dedup/LINEHINT-PREREGISTRATION.md): is X in the top 5 of any query?

  /home/user/venv-c/bin/python -E -s line_hint_eval.py dev|primary|secondary

dev: round-1 drafts not in A or round 2 (base..commented commit). primary: A tasks, the N diff stored in
dedup/runs.jsonl. secondary: round-2 drafts. Writes dedup/linehint-<mode>.csv (task, X, ranks, sizes; no code).
"""
import csv
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from line_hint import build_index, hints  # noqa: E402
from reuse_draft_check import commented_of  # noqa: E402
from reuse_prepare import fetch, git, repo_dir  # noqa: E402

DEV = {("ioBroker/ioBroker.js-controller", "3087"), ("microsoft/vscode-pull-request-github", "7859"),
       ("PrairieLearn/PrairieLearn", "13283"), ("CherryHQ/cherry-studio", "11379"), ("camunda/camunda-modeler", "5459"),
       ("open-metadata/OpenMetadata", "25055")}
KEYS = ["task", "x", "diff_chars", "queries", "shown", "x_rank", "found", "pooled_rank", "words_only_rank",
        "words_only_found", "seconds", "status", "error"]


def draft_diff(repo, base, commented):
    d = repo_dir(repo)
    return git(d, "diff", "--no-color", "-U0", "-M", fetch(d, base), fetch(d, commented), "--")


def tasks(mode):
    if mode == "dev":
        com = {(r["repo"], r["pr"]): r["commented"] for r in csv.DictReader(open(os.path.join(HERE, "reuse-f.csv")))}
        for line in open(os.path.join(HERE, "reuse-tasks.jsonl")):
            t = json.loads(line)
            key = (t["repo"], str(t["pr"]))
            if key in DEV:
                yield t, (lambda t=t, c=com[key]: draft_diff(t["repo"], t["base"], c))
    elif mode == "secondary":
        com = commented_of(os.path.join(HERE, "reuse2-tasks.csv"), os.path.join(HERE, "reuse-source/reuse2-commits.csv"))
        for line in open(os.path.join(HERE, "reuse2-tasks.jsonl")):
            t = json.loads(line)
            yield t, (lambda t=t, c=com[(t["repo"], str(t["pr"]))]: draft_diff(t["repo"], t["base"], c))
    else:
        by = {f"A:{t['repo']}#{t['pr']}": t for t in map(json.loads, open(os.path.join(HERE, "reuse2-tasks.jsonl")))}
        for r in map(json.loads, open(os.path.join(HERE, "dedup/runs.jsonl"))):
            if r["set"] == "A" and r["cond"] == "N":
                yield by[r["task"]], (lambda r=r: r["diff"] or "")


def x_names(t):
    x = t["x"]
    return set(x) if isinstance(x, list) else set(x.split(";"))


def rank_of(items, xs):
    best, pooled = None, {}
    for it in items:
        for k, p in enumerate(it["picks"], 1):
            if p["name"] in xs:
                best = k if best is None else min(best, k)
            key = (p["path"], p["start"], p["name"])
            pooled[key] = min(pooled.get(key, (99, 0)), (k, -p["score"]))
    order = sorted(pooled, key=lambda k: pooled[k])
    pr = next((i for i, k in enumerate(order, 1) if k[2] in xs), None)
    return best, pr, len(pooled)


def main(mode):
    out = os.path.join(HERE, f"dedup/linehint-{mode}.csv")
    rows = []
    for t, get_diff in tasks(mode):
        t0 = time.time()
        row = {"task": f"{t['repo']}#{t['pr']}", "x": ";".join(sorted(x_names(t)))}
        try:
            d = repo_dir(t["repo"])
            base = fetch(d, t["base"])
            diff = get_diff()
            row["diff_chars"] = len(diff)
            items = hints(d, base, diff, built=build_index(d, base))
            best, pooled, shown = rank_of(items, x_names(t))
            plain = hints(d, base, diff, rich=False, sites=False, built=build_index(d, base, rich=False, sites=False))
            wbest, _, _ = rank_of(plain, x_names(t))
            row.update(queries=len(items), shown=shown, x_rank=best or "", found=int(best is not None),
                       pooled_rank=pooled or "", words_only_rank=wbest or "", words_only_found=int(wbest is not None),
                       status="ok")
        except Exception as err:  # recorded per task
            row.update(status="error", error=str(err).split("\n")[0][:200], found=0, words_only_found=0)
        row["seconds"] = int(time.time() - t0)
        rows.append(row)
        print(row["task"], row.get("status"), "q", row.get("queries"), "shown", row.get("shown"), "rank", row.get("x_rank"),
              "pooled", row.get("pooled_rank"), "words", row.get("words_only_rank"), f"{row['seconds']}s",
              row.get("error", ""), flush=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, KEYS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    shown = [r["shown"] for r in rows if isinstance(r.get("shown"), int)]
    print(f"{mode}: X in top {5} of a query for {sum(r['found'] for r in rows)} of {len(rows)} tasks; words only "
          f"{sum(r['words_only_found'] for r in rows)}; shown median {statistics.median(shown) if shown else 0}, "
          f"max {max(shown) if shown else 0}")


if __name__ == "__main__":
    main(sys.argv[1])
