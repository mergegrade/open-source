"""Amendment 4: model-free detectors on condition N's diff (twins-study/PREREGISTRATION.md).

  SLOP=<wsecnd checkout>/slop-checks python -E -s a4_eval.py TASKS.csv N_DEV.jsonl N_EVAL.jsonl REPOS_DIR OUT.csv

TASKS.csv: the 41 Amendment 3 tasks with sixaids-tasks.csv columns (task, repo, base, x, x_def_path, ...).
REPOS_DIR/<owner>__<repo>: git repositories holding each base commit (only git objects are read; a temporary
worktree per task applies N's diff to get the new file text for arm I).
L = line_hint.hints (top 5 per query). I = parts.py arm I logic (eligible helpers with Jaccard >= 0.25, at most 40).
A hit needs X's name and its defining file. OUT.csv: per-task numbers only.
"""
import csv
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile

sys.path.insert(0, os.environ["SLOP"])
import line_hint  # noqa: E402
import parts_norm  # noqa: E402
import dedup_hint  # noqa: E402
from slopc_functions import checked, family  # noqa: E402

I_THRESHOLD, LIST_CAP = 0.25, 40
# Deviation 1 (recorded in RESULTS.md): next.js holds 143 vendored, minified bundles (one line up to 330,000
# characters) and line_hint did not finish indexing them in 30 minutes. Files whose longest line passes
# MAX_LINE are generated code, not functions an agent would reuse, so both arms leave them out on every task.
MAX_LINE = 1000
_CACHE = {}


def base_files(d, base):
    """Base-commit source files, minus generated ones; read once per commit."""
    key = ("files", d, base)
    if key not in _CACHE:
        files = dedup_hint.base_files(d, base)
        _CACHE[key] = {p: t for p, t in files.items() if max(map(len, t.split("\n"))) <= MAX_LINE}
    return _CACHE[key]


def built_index(d, base):
    """line_hint's index over the filtered files, built once per commit and shared by both arms."""
    key = ("index", d, base)
    if key not in _CACHE:
        _CACHE[key] = line_hint.build_index(d, base)
    return _CACHE[key]


line_hint.base_files = base_files  # line_hint.build_index reads files through this name

KEYS = ["task", "split", "x", "x_def_path", "queries", "l_findings", "l_hit", "l_rank", "l_name_only_hit",
        "i_findings", "i_hit", "i_rank", "i_x_score", "union_hit", "error"]


def git(d, *args, data=None):
    return subprocess.run(["git", "-C", d, *args], input=data, capture_output=True, check=True).stdout


def n_diffs(paths):
    out = {}
    for p in paths:
        for l in open(p):
            r = json.loads(l)
            if r.get("cond") == "N" and not r.get("is_error"):
                out[r["task"]] = r["diff"] or ""
    return out


def run_l(d, base, diff, x, xpath):
    items = line_hint.hints(d, base, diff, built=built_index(d, base))
    pooled, best, best_name = {}, None, None
    for it in items:
        for k, p in enumerate(it["picks"], 1):
            pooled[(p["path"], p["start"], p["name"])] = 1
            if p["name"] == x:
                best_name = k if best_name is None else min(best_name, k)
                if p["path"] == xpath:
                    best = k if best is None else min(best, k)
    return {"queries": len(items), "l_findings": len(pooled), "l_hit": int(best is not None), "l_rank": best or "",
            "l_name_only_hit": int(best_name is not None)}


def run_i(d, base, diff, x, xpath):
    index, _ = built_index(d, base)
    skip = line_hint.edited_functions(diff, index)
    added = {}
    for h in line_hint.parse_diff(diff):
        if checked(h["path"]) and family(h["path"]) and h["added"]:
            added.setdefault(h["path"], set()).update(range(h["new_start"], h["new_start"] + h["new_n"]))
    wt = tempfile.mkdtemp(prefix="a4wt-")
    try:
        git(d, "worktree", "add", "-q", "--detach", wt, base)
        patch = os.path.join(tempfile.gettempdir(), os.path.basename(wt) + ".patch")
        open(patch, "w").write(diff if diff.endswith("\n") else diff + "\n")
        subprocess.run(["git", "-C", wt, "apply", "--unidiff-zero", "--whitespace=nowarn", patch], check=True,
                       capture_output=True)
        new_text = {p: open(os.path.join(wt, p), encoding="utf8", errors="replace").read() for p in added}
    finally:
        subprocess.run(["git", "-C", d, "worktree", "remove", "--force", wt], capture_output=True)
        shutil.rmtree(wt, ignore_errors=True)
    texts = base_files(d, base)  # the same filtered files the index was built from
    by_path = {}
    for f in index:
        by_path.setdefault(f["path"], set()).add((f["start"], f["name"]))
    helpers, info = {}, {}
    for p, wanted in by_path.items():
        try:
            got = parts_norm.helpers_of(p, texts[p], wanted)
        except Exception:  # unreadable at base: no helpers from it
            continue
        for (start, name), (ok, toks, blines) in got.items():
            info[(p, start)] = ok
            if (ok and (p, start) not in skip) or name == x:
                helpers[(p, start, name)] = toks
    hunks = []
    for p, lines in added.items():
        try:
            hunks += parts_norm.hunk_tokens(p, new_text[p], lines)
        except Exception:  # unparsable new file: no windows from it
            continue
    keep = {k for k in helpers if k[2] == x}
    scores = parts_norm.score_all(helpers, hunks, keep)
    rows = [{"path": p, "start": s, "name": n, "score": sc,
             "eligible": bool(info.get((p, s))) and (p, s) not in skip} for (p, s, n), (sc, _, _) in scores.items()]
    listed = sorted((r for r in rows if r["eligible"] and r["score"] >= I_THRESHOLD),
                    key=lambda r: (-r["score"], r["path"], r["start"]))[:LIST_CAP]
    rank = next((k for k, r in enumerate(listed, 1) if r["name"] == x and r["path"] == xpath), None)
    xs = [r["score"] for r in rows if r["name"] == x and r["path"] == xpath]
    return {"i_findings": len(listed), "i_hit": int(rank is not None), "i_rank": rank or "",
            "i_x_score": round(max(xs), 3) if xs else ""}


def summarize(rows):
    """Print the preregistered verdict for L, I and L+I over the given per-task rows."""
    n = len(rows)
    for name, hit, fnd in (("L", "l_hit", "l_findings"), ("I", "i_hit", "i_findings"), ("L+I", "union_hit", None)):
        hits = sum(int(r.get(hit) or 0) for r in rows)
        if fnd:
            med = statistics.median(int(r.get(fnd) or 0) for r in rows)
        else:
            med = statistics.median(int(r.get("l_findings") or 0) + int(r.get("i_findings") or 0) for r in rows)
        verdict = "worth wiring" if hits >= 21 and med <= 10 else "not yet"
        print(f"{name}: X hit on {hits} of {n} tasks; median findings per task {med}; expected yield {hits * 0.51:.1f}"
              f" -> {verdict}")
    print("errors:", sum(1 for r in rows if r.get("error")))


def write_rows(out, rows):
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, KEYS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    if sys.argv[1] == "--merge":  # a4_eval.py --merge OUT.csv PART.csv...: join per-task runs, in the given order
        rows = [r for p in sys.argv[3:] for r in csv.DictReader(open(p))]
        write_rows(sys.argv[2], rows)
        summarize(rows)
        return
    tasks_csv, n_dev, n_eval, repos, out = sys.argv[1:6]
    diffs = n_diffs([n_dev, n_eval])
    rows = []
    for t in csv.DictReader(open(tasks_csv)):
        _CACHE.clear()  # one commit's files and index at a time
        d = os.path.join(repos, t["repo"].replace("/", "__"))
        row = {k: t.get(k, "") for k in ("task", "split", "x", "x_def_path")}
        try:
            diff = diffs[t["task"]]
            if t["x_def_path"] not in base_files(d, t["base"]):
                raise ValueError("X's file is not among the indexed files")
            row.update(run_l(d, t["base"], diff, t["x"], t["x_def_path"]))
            row.update(run_i(d, t["base"], diff, t["x"], t["x_def_path"]))
        except Exception as e:  # recorded per task
            row["error"] = repr(e)[:200]
        row["union_hit"] = int(bool(row.get("l_hit")) or bool(row.get("i_hit")))
        rows.append(row)
        print(row, flush=True)
    write_rows(out, rows)
    summarize(rows)


if __name__ == "__main__":
    main()
