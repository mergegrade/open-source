"""Step 1 of SLOPC2-PREREGISTRATION.md: gold pairs (the maintainer's named function next to the new code).

  /home/user/venv-c/bin/python slopc2_gold.py   -> slopc2-gold-pairs.csv (same columns as slopc-run-dev-pairs.csv
                                                    plus comment_id), and prints what was found or not.

For each located dev `function` comment whose two shape labellers agree on a non-empty name: the smallest unit in
slopc-run-dev-pairs.csv covering the comment line (+-10), and every function of that name in the base tree of the
same target (any checked path of the unit's language family), whatever its callable flag.
"""
import csv
import shutil

from slopc_analyze import NEAR, load, rows
from slopc_functions import checked, extract, family
from slopc_run import git, read_blobs, shallow_pair

OUT = "slopc2-gold-pairs.csv"


def covering_unit(pairs, key, path, line):
    units = {(p["unit"], p["new_path"], int(p["new_start"]), int(p["new_end"])): p for p in pairs
             if p["key"] == key and p["new_path"] == path and int(p["new_start"]) - NEAR <= line <= int(p["new_end"]) + NEAR}
    if not units:
        return None
    return min(units.values(), key=lambda p: int(p["new_end"]) - int(p["new_start"]))


def named_functions(repo, base, head, fam, name):
    root = shallow_pair(repo, base, head)
    try:
        paths = [p for p in git(root, "ls-tree", "-r", "-z", "--name-only", base).split("\0")
                 if p and checked(p) and family(p) == fam]
        found = []
        for p, text in read_blobs(root, base, paths).items():
            if name not in text:
                continue
            for f in extract(p, text):
                if f["name"] == name:
                    found.append({**f, "path": p})
        return found
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    targets, pairs, _, located = load("dev")
    shape = {r["comment_id"]: r for r in rows("slopc2-shape-agreed.csv")}
    agreed = {r["comment_id"]: r for r in rows("slopc-kinds-agreed.csv")}
    out, fields = [], list(pairs[0].keys()) + ["comment_id"]
    for c in located:
        if c["kind"] != "function":
            continue
        cid = next((i for i, r in agreed.items() if r["path"] == c["path"] and int(float(r["line"] or 0)) == c["line"]
                    and r["split"] == "dev"), None)
        s = shape.get(cid or "")
        name = (s or {}).get("named", "")
        if not name:
            print(c["key"], c["path"], c["line"], "no agreed name")
            continue
        unit = covering_unit(pairs, c["key"], c["path"], c["line"])
        if not unit:
            print(c["key"], name, "no covering unit")
            continue
        t = targets[c["key"]]
        fns = named_functions(t["repo"], t["base"], t["head"], family(unit["new_path"]), name)
        print(c["key"], name, f"{len(fns)} base function(s)")
        for f in fns:
            out.append({**{k: unit[k] for k in pairs[0] if k.startswith("new_") or k in ("key", "role", "repo", "head", "base", "unit")},
                        "cand_path": f["path"], "cand_name": f["name"], "cand_start": f["start"], "cand_end": f["end"],
                        "cand_callable": int(bool(f["callable"])), "cand_params_min": f["params_min"],
                        "cand_params_max": "" if f["params_max"] is None else f["params_max"],
                        "cos": "", "emb_rank": "", "jaccard": "", "shared_calls": "", "api_rank": "", "comment_id": cid})
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fields)
        w.writeheader()
        w.writerows(out)
    print(len(out), "gold pairs ->", OUT)


if __name__ == "__main__":
    main()
