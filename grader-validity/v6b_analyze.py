#!/usr/bin/env python3
"""V6b analysis (V6B-PREREGISTRATION.md).

    uv run --with statsmodels --with pandas --with scipy python3 v6b_analyze.py ~/Programming/goodcodebench-data
    → results-v6b.json and printed tables
"""

import gzip
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

from v6_analyze import DELTAS, clogit, concordance, informative, load, scored, summarise

HERE = Path(__file__).resolve().parent
MIN_TASKS = 15


def judge_flags(data: Path) -> dict:
    out = {}
    for line in gzip.open(data / "gate1_1269_runs.jsonl.gz", "rt"):
        m = json.loads(line)
        judges = m["judges"].values()
        out[(m["model_id"], m["task_id"])] = {
            "nonsub": any(v.get("substantive_improvement") is False for v in judges),
            "behav": any(v.get("behavior_preserved") is False or v.get("no_regression") is False for v in judges),
            "files": len(set(re.findall(r"(?m)^diff --git a/(\S+)", m.get("candidate_patch") or ""))),
        }
    return out


def size_matched(df) -> dict:
    """Concordance over pairs whose after files differ by at most 10% in length and whose changed lines
    differ by at most a factor of 2 (or are both at most 10)."""
    per_task = {}
    for task, g in df.groupby("task"):
        rows = list(zip(g["resolved"], g["after"], g["after_lines"], g["changed"]))
        wins = n = 0.0
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if a[0] == b[0]:
                    continue
                r, u = (a, b) if a[0] > b[0] else (b, a)
                if abs(r[2] - u[2]) > 0.1 * max(r[2], u[2]):
                    continue
                if not (max(r[3], u[3]) <= 10 or max(r[3], u[3]) <= 2 * max(1, min(r[3], u[3]))):
                    continue
                diff = r[1] - u[1]
                wins += 1.0 if diff > 0 else 0.5 if diff == 0 else 0.0
                n += 1
        if n:
            per_task[task] = (wins, n)
    return summarise(per_task)


def analyse(sub) -> dict:
    inf = informative(sub)
    out = {"tasks": int(inf["task"].nunique()), "runs": len(inf)}
    out["concordance"] = summarise(concordance(inf, "after"))
    static = {d: summarise(concordance(informative(sub.dropna(subset=[d])), d, higher_better=False)) for d in DELTAS}
    static["fewer_lines_after"] = summarise(concordance(inf, "after_lines", higher_better=False))
    out["static"] = static
    best = max((v["concordance"] for v in static.values() if v["concordance"] is not None), default=None)
    out["best_static"] = best
    try:
        fit = clogit(inf, ["after10", "log_lines", "log_changed"])
        b, e = fit.params["after10"], fit.bse["after10"]
        out["clogit"] = {"or_per_10": round(math.exp(b), 3), "ci": [round(math.exp(b - 1.96 * e), 3), round(math.exp(b + 1.96 * e), 3)], "p": float(fit.pvalues["after10"])}
    except Exception as err:  # reported, not hidden
        out["clogit"] = {"error": str(err)}
    out["size_matched"] = size_matched(inf)
    c = out["concordance"]
    if out["tasks"] < MIN_TASKS:
        out["verdict"] = "no verdict (fewer than 15 informative tasks)"
    else:
        holds = c["ci"][0] > 0.5 and best is not None and c["concordance"] > best
        cl = out["clogit"]
        sm = out["size_matched"]
        beyond = ("ci" in cl and cl["ci"][0] > 1) or (sm["pairs"] >= 100 and sm.get("ci", [0])[0] > 0.5)
        out["verdict"] = {"signal_holds": bool(holds), "beyond_size": bool(beyond)}
    return out


def main() -> None:
    data = Path(sys.argv[1]).expanduser()
    df = load(data)
    flags = judge_flags(data)
    for k in ("nonsub", "behav", "files"):
        df[k] = [flags[(m, t)][k] for m, t in zip(df["model"], df["task"])]
    s = scored(df)
    s["after10"] = s["after"] / 10
    s["log_lines"] = np.log(s["after_lines"].clip(lower=1))
    s["log_changed"] = np.log1p(s["changed"])
    res = {}
    res["V6_reference"] = analyse(s)
    res["1_unanimous"] = analyse(s[(s["resolved"] == 1) | (s["votes"] == 0)])
    res["2a_nonsubstantive"] = analyse(s[(s["resolved"] == 1) | s["nonsub"]])
    res["2b_no_behaviour_flag"] = analyse(s[(s["resolved"] == 1) | ~s["behav"]])
    single = s[s["files"] == 1]
    res["3_single_file"] = analyse(single)
    res["overlap_1_and_2b"] = analyse(s[(s["resolved"] == 1) | ((s["votes"] == 0) & ~s["behav"])])
    res["3_single_file_by_category"] = {c: summarise(concordance(informative(single[single["category"] == c]), "after")) for c in sorted(single["category"].unique())}
    (HERE / "results-v6b.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
