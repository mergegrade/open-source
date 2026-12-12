"""C1, C2, C3 and C5 verdicts (C-PREREGISTRATION.md) from c-results.jsonl and the review files.

    python3 c_analyze.py            -> prints the verdicts and writes results-c.json
    python3 c_analyze.py r2         -> the same for amendment 3's round: c-results-r2.jsonl,
                                       c3-review-r2.csv, c2-review-r2.csv -> results-c-r2.json

Inputs (all in this folder): c-results.jsonl (c-run.mjs), e1-files.csv, c1-labels.csv
(id,mutual[,note]; mutual is yes or no, written before C1 ran), c3-review.csv
(repo,pr,cycle,verdict[,note]; cycle = files joined by " > " as reported, verdict true or false) and
c2-review.csv (repo,pr,file,category[,note]; category a-f for each disagreement). A verdict whose
review rows are missing reads "pending", never pass.
"""

from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROUND = f"-{sys.argv[1]}" if len(sys.argv) > 1 else ""


def rows(name: str) -> list[dict[str, str]]:
    path = HERE / name
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


def results() -> list[dict]:
    path = HERE / f"c-results{ROUND}.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line.strip()]


def part_path(path: str) -> str:
    """The same name e1-transform.mjs's partPath gives the S1 part file."""
    p = Path(path)
    return str(p.with_name(f"{p.stem}_part{p.suffix}"))


def c1(res: list[dict]) -> dict:
    labels = {r["id"]: r["mutual"].strip().lower() == "yes" for r in rows("c1-labels.csv")}
    paths = {r["id"]: (r["path"], part_path(r["path"])) for r in rows("e1-files.csv")}
    runs = [r for r in res if r.get("study") == "C1"]
    s1 = [r for r in runs if r["variant"] == "S1"]
    controls = [r for r in runs if r["variant"] != "S1"]

    def pair_found(r: dict) -> bool:
        main, part = paths[r["id"]]
        return any(main in c["files"] and part in c["files"] for c in r.get("cycles", []))

    mutual = [r for r in s1 if labels.get(r["id"]) is True]
    not_mutual = [r for r in s1 if labels.get(r["id"]) is False]
    unlabelled = [r["id"] for r in s1 if r["id"] not in labels]
    found = sum(pair_found(r) for r in mutual)
    recall = found / len(mutual) if mutual else None
    control_cycles = sum(len(r.get("cycles", [])) for r in controls)
    control_errors = sum("error" in r for r in controls)
    false_pairs = sum(pair_found(r) for r in not_mutual)
    errors = sum("error" in r for r in runs)
    if unlabelled or not s1:
        verdict = "pending"
    else:
        ok = recall is not None and recall >= 0.95 and control_cycles == 0 and control_errors == 0 and false_pairs <= 1
        verdict = "pass" if ok else "fail"
    return {
        "s1_runs": len(s1), "mutual": len(mutual), "found": found, "recall": recall,
        "not_mutual": len(not_mutual), "not_mutual_reported": false_pairs,
        "control_runs": len(controls), "control_new_cycles": control_cycles, "errors": errors,
        "unlabelled": unlabelled, "verdict": verdict,
    }


def kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def c2(res: list[dict]) -> dict:
    review = {(r["repo"], int(r["pr"]), r["file"]): r["category"].strip().lower() for r in rows(f"c2-review{ROUND}.csv")}
    runs = [r for r in res if r.get("study") == "C2"]
    by_group: dict[str, list[tuple[bool, bool]]] = {}
    categories: dict[str, int] = {}
    unreviewed = 0
    other_failed = 0
    for run in runs:
        for f in run.get("files", []):
            theirs = f["theirs"]
            if "cycle" not in theirs:
                other_failed += 1
                continue
            by_group.setdefault(run["group"], []).append((f["ours"], theirs["cycle"]))
            if f["ours"] != theirs["cycle"]:
                cat = review.get((run["repo"], run["pr"], f["file"]))
                if cat is None:
                    unreviewed += 1
                else:
                    categories[cat] = categories.get(cat, 0) + 1
    pairs = [p for group in by_group.values() for p in group]
    agreement = sum(a == b for a, b in pairs) / len(pairs) if pairs else None
    unexplained = categories.get("f", 0)
    if not runs or unreviewed:
        verdict = "pending"
    else:
        verdict = "pass" if agreement is not None and agreement >= 0.90 and unexplained <= 0.02 * len(pairs) else "fail"
    groups = {g: {"files": len(p), "agreement": sum(a == b for a, b in p) / len(p), "kappa": kappa(p), "ours_cycle": sum(a for a, _ in p), "theirs_cycle": sum(b for _, b in p)} for g, p in by_group.items()}
    return {
        "prs": len(runs), "pr_errors": sum("error" in r for r in runs), "files": len(pairs), "agreement": agreement,
        "kappa": kappa(pairs), "groups": groups, "categories": categories, "other_tool_failed": other_failed,
        "unreviewed_disagreements": unreviewed, "verdict": verdict,
    }


def c3_c5(res: list[dict]) -> tuple[dict, dict]:
    review = {(r["repo"], int(r["pr"]), r["cycle"].strip()): r["verdict"].strip().lower() == "true" for r in rows(f"c3-review{ROUND}.csv")}
    runs = [r for r in res if r.get("study") == "C3"]
    ok = [r for r in runs if "error" not in r]
    flagged = [r for r in ok if r.get("cycles")]
    reported = [(r["repo"], r["pr"], " > ".join(c["files"])) for r in flagged for c in r["cycles"]]
    reviewed = [review[k] for k in reported if k in review]
    false = sum(not v for v in reviewed)
    errors = len(runs) - len(ok)
    flag_rate = len(flagged) / len(ok) if ok else None
    false_ok = false <= 1 if len(reported) < 20 else false <= 0.05 * len(reported)
    if not runs or len(reviewed) < len(reported):
        verdict = "pending"
    else:
        passed = flag_rate is not None and flag_rate <= 0.05 and false_ok and errors <= 0.05 * len(runs)
        verdict = "pass" if passed else "fail"
    c3 = {
        "prs": len(runs), "errors": errors, "flagged_prs": len(flagged), "flag_rate": flag_rate,
        "reported_cycles": len(reported), "reviewed": len(reviewed), "false_cycles": false,
        "incomplete": sum(bool(r.get("incomplete")) for r in ok),
        "by_group": {g: {"prs": sum(r["group"] == g for r in ok), "flagged": sum(r["group"] == g for r in flagged)} for g in sorted({r["group"] for r in runs})},
        "verdict": verdict,
    }
    times = [r["ms"] for r in ok]
    checkouts = [r["checkoutMs"] for r in ok if "checkoutMs" in r]
    c5 = {
        "runs": len(times), "median_ms": statistics.median(times) if times else None, "max_ms": max(times) if times else None,
        "checkout_median_ms": statistics.median(checkouts) if checkouts else None,
        "verdict": "pending" if not times else ("pass" if statistics.median(times) <= 5000 and max(times) <= 30000 else "fail"),
    }
    return c3, c5


def main() -> None:
    res = results()
    c3, c5 = c3_c5(res)
    out = {"C1": c1(res), "C2": c2(res), "C3": c3, "C5": c5}
    (HERE / f"results-c{ROUND}.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf8")
    for name, part in out.items():
        print(name, part["verdict"], json.dumps({k: v for k, v in part.items() if k != "verdict"}))


if __name__ == "__main__":
    main()
