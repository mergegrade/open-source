"""Step 0 of SLOPC-PREREGISTRATION.md: agreement on comment kinds and the stop rules.

  python3 -I slopc_kinds.py

Reads slop1c-labels-agreed.csv, slopc-kinds-claude.csv, slopc-kinds-codex.csv, slop1c-targets.csv and
slop1c-run-targets.csv; writes slopc-kinds-agreed.csv and prints the counts.
"""
import csv
from collections import Counter

SOURCE_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py", ".java")
MIN_FUNCTION = 30
MIN_AGREEMENT = 0.70


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def located_keys():
    """Comment ids that 1c could place: evaluation positive targets that ran ok."""
    status = {r["key"]: r["status"] for r in rows("slop1c-run-targets.csv")}
    ok = {(t["repo"], t["pr"], t["commit"]) for t in rows("slop1c-targets.csv")
          if t["role"] == "pos" and status.get(t["key"]) == "ok"}
    return ok


def is_located(r, ok):
    try:
        line = int(float(r["line"]))
    except ValueError:
        line = 0
    placed = line > 0 and r["path"].endswith(SOURCE_EXT)
    return placed and (r["repo"], r["pr"], r["original_commit_id"]) in ok


def main():
    base = [r for r in rows("slop1c-labels-agreed.csv") if r["class"] == "existing" and r["bot"] != "1"]
    a = {r["comment_id"]: r["kind"] for r in rows("slopc-kinds-claude.csv")}
    b = {r["comment_id"]: r["kind"] for r in rows("slopc-kinds-codex.csv")}
    ok = located_keys()
    out, pairs = [], Counter()
    for r in base:
        ka, kb = a.get(r["comment_id"], ""), b.get(r["comment_id"], "")
        pairs[(ka, kb)] += 1
        kind = ka if ka and ka == kb else ""
        out.append({"comment_id": r["comment_id"], "split": r["split"], "repo": r["repo"], "pr": r["pr"],
                    "path": r["path"], "line": r["line"], "original_commit_id": r["original_commit_id"],
                    "claude": ka, "codex": kb, "kind": kind,
                    "located": int(r["split"] == "eval" and is_located(r, ok))})
    with open("slopc-kinds-agreed.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    both = [o for o in out if o["claude"] and o["codex"]]
    agree = sum(o["claude"] == o["codex"] for o in both) / max(len(both), 1)
    func_eval = [o for o in out if o["kind"] == "function" and o["split"] == "eval"]
    func_loc = sum(o["located"] for o in func_eval)
    print(f"comments {len(out)}, labelled by both {len(both)}, agreement {agree:.1%}")
    for split in ("dev", "eval"):
        print(split, dict(Counter(o["kind"] or "disagree" for o in out if o["split"] == split)))
    print(f"function positives in evaluation: {len(func_eval)}, located: {func_loc}")
    print("disagreements:", {f"{k[0]}/{k[1]}": v for k, v in pairs.items() if k[0] != k[1]})
    stops = []
    if agree < MIN_AGREEMENT:
        stops.append(f"kind agreement {agree:.1%} < 70%")
    if func_loc < MIN_FUNCTION:
        stops.append(f"located function positives {func_loc} < {MIN_FUNCTION}")
    print("STOP: " + "; ".join(stops) if stops else "step 0 passes")


if __name__ == "__main__":
    main()
