#!/usr/bin/env python3
"""T2 analysis (T2-PREREGISTRATION.md).

    uv run --with scipy python3 t2_analyze.py [~/Programming/e1-data "<judgements, e.g. 1A 2B 3= …>"]
    → results-t2.json and a printed summary (results-t2.md is written by hand from the JSON)
"""
import csv
import hashlib
import json
import random
import re
import sys
from pathlib import Path

from scipy import stats

HERE = Path(__file__).resolve().parent
SEED, RESAMPLES = 20261216, 2000
CRITERIA = ["cohesion", "analysability", "naming", "error_handling", "types", "testability", "comments", "dead_code",
            "file_length", "unchecked_casts"]


def boot(values: list[float]) -> dict:
    if not values:
        return {"n": 0}
    rng = random.Random(SEED)
    n = len(values)
    means = sorted(sum(rng.choice(values) for _ in range(n)) / n for _ in range(RESAMPLES))
    return {"n": n, "mean": round(sum(values) / n, 2), "ci95": [round(means[int(0.025 * RESAMPLES)], 2), round(means[int(0.975 * RESAMPLES) - 1], 2)]}


def main() -> None:
    e1 = {(r["id"], r["version"]): r for r in map(json.loads, open(HERE / "e1-scores.jsonl")) if r["status"] == "scored"}
    t2 = [json.loads(l) for l in open(HERE / "t2-scores.jsonl")]
    clean = {r["id"]: r for r in t2 if r["version"] == "clean" and r["status"] == "scored"}
    check = [r for r in t2 if r["version"] == "original_check"]
    cleanups = list(csv.DictReader(open(HERE / "t2-cleanups.csv")))
    out: dict = {}
    out["cleanup_status"] = {s: sum(1 for r in cleanups if r["status"] == s) for s in {r["status"] for r in cleanups}}
    out["cleanup_failures"] = [{"id": r["id"], "detail": r["detail"]} for r in cleanups if r["status"] != "ok"]
    out["engine_check"] = {"rows": len(check), "within_0_1": sum(1 for r in check if r["status"] == "scored" and abs(r["score"] - e1[(r["id"], "original")]["score"]) <= 0.1 + 1e-9),
                           "diffs": [round(r["score"] - e1[(r["id"], "original")]["score"], 2) for r in check if r["status"] == "scored"]}

    ids = sorted(i for i in clean if (i, "original") in e1 and (i, "S1_main") in e1 and (i, "S1_part") in e1)
    rows = []
    for i in ids:
        o, m, p, c = e1[(i, "original")], e1[(i, "S1_main")], e1[(i, "S1_part")], clean[i]
        split = (m["score"] * m["lines"] + p["score"] * p["lines"]) / (m["lines"] + p["lines"])
        rows.append({"id": i, "clean_delta": c["score"] - o["score"], "split_delta": split - o["score"],
                     "diff": (c["score"] - o["score"]) - (split - o["score"]),
                     "lines_removed_share": 1 - c["lines"] / o["lines"],
                     **{f"crit:{k}": c["criteria"][k] - o["criteria"][k] for k in CRITERIA}})
    out["files"] = len(rows)
    d = boot([r["diff"] for r in rows])
    out["primary"] = {"clean_minus_split": d, "clean_delta": boot([r["clean_delta"] for r in rows]),
                      "split_delta": boot([r["split_delta"] for r in rows])}
    lo, hi = d.get("ci95", [None, None])
    out["reading"] = ("H10 refuted (cleanup rises more than the split)" if lo is not None and lo > 0 else
                      "H10 supported (cleanup rises less than the split)" if hi is not None and hi < 0 else "H10 inconclusive")

    sec: dict = {"per_criterion_clean": {k: boot([r[f"crit:{k}"] for r in rows]) for k in CRITERIA},
                 "lines_removed_share": boot([r["lines_removed_share"] for r in rows])}
    cu = {r["id"]: r for r in cleanups if r["status"] == "ok"}
    dd = [int(cu[r["id"]]["dup_before"]) - int(cu[r["id"]]["dup_after"]) for r in rows]
    du = [int(cu[r["id"]]["unused_before"]) - int(cu[r["id"]]["unused_after"]) for r in rows]
    cd = [r["clean_delta"] for r in rows]
    sec["dup_windows_removed"] = boot(dd)
    sec["unused_definitions_removed"] = boot(du)
    for name, xs in (("spearman_dup_removed_vs_clean_delta", dd), ("spearman_unused_removed_vs_clean_delta", du),
                     ("spearman_lines_removed_vs_clean_delta", [r["lines_removed_share"] for r in rows])):
        res = stats.spearmanr(xs, cd)
        sec[name] = {"rho": round(float(res.statistic), 3), "p": round(float(res.pvalue), 4)}
    out["secondary"] = sec

    if len(sys.argv) > 2:
        data, raw = Path(sys.argv[1]).expanduser(), sys.argv[2]
        blob = (data / "t2" / "key.json").read_text()
        key = json.loads(blob)
        votes = dict(re.match(r"(\d+)([AB=])", t).groups() for t in raw.split() if re.match(r"\d+[AB=]$", t))
        by_id = {r["id"]: r for r in rows}
        agree = n = 0
        human = {"clean": 0, "split": 0, "same": 0}
        for k, v in key.items():
            vote = votes.get(k)
            if vote is None:
                continue
            pick = "same" if vote == "=" else ("clean" if (vote == "A") == (v["A"] == "clean") else "split")
            human[pick] += 1
            r = by_id.get(v["id"])
            if r is None or pick == "same":
                continue
            grader = "clean" if r["clean_delta"] > r["split_delta"] else "split" if r["clean_delta"] < r["split_delta"] else "same"
            n += 1
            agree += grader == pick
        out["human"] = {"key_sha256": hashlib.sha256(blob.encode()).hexdigest(), "answered": len(votes), "preferences": human,
                        "grader_agreement_on_non_ties": {"agree": agree, "n": n, "share": round(agree / n, 3) if n else None}}

    (HERE / "results-t2.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in out if k != "secondary"}, indent=1))


if __name__ == "__main__":
    main()
