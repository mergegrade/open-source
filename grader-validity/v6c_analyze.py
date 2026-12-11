#!/usr/bin/env python3
"""V6c (V6C-PREREGISTRATION.md): recombine the stored per-criterion scores and rerun V6/V6b.

    uv run --with statsmodels --with pandas --with scipy python3 v6c_analyze.py ~/Programming/goodcodebench-data
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

from v6_analyze import load, scored
from v6b_analyze import analyse, judge_flags

HERE = Path(__file__).resolve().parent
LLM = {"cohesion": 3, "analysability": 3, "naming": 2, "error_handling": 2, "types": 2, "testability": 2, "comments": 1, "dead_code": 1}
MACHINE = {"file_length": 1, "unchecked_casts": 1}
VARIANTS = {"full": {**LLM, **MACHINE}, "no_length": {**LLM, "unchecked_casts": 1}, "llm_only": LLM}
VARIANTS.update({f"single:{c}": {c: 1} for c in {**LLM, **MACHINE}})


def combine(criteria: dict, weights: dict) -> float:
    mean = sum(w * criteria[c] for c, w in weights.items()) / sum(weights.values())
    return (mean - 1) / 4 * 100


def main() -> None:
    data = Path(sys.argv[1]).expanduser()
    crit = {}
    for line in open(HERE / "v6-scores.jsonl"):
        row = json.loads(line)
        if row.get("criteria"):
            crit[row["key"]] = row["criteria"]
    df = load(data)
    flags = judge_flags(data)
    for k in ("nonsub", "behav", "files"):
        df[k] = [flags[(m, t)][k] for m, t in zip(df["model"], df["task"])]
    base = scored(df)
    base = base[[f"after:{m}:{t}" in crit for m, t in zip(base["model"], base["task"])]].copy()
    base["log_lines"] = np.log(base["after_lines"].clip(lower=1))
    base["log_changed"] = np.log1p(base["changed"])
    out = {}
    for name, weights in VARIANTS.items():
        s = base.copy()
        s["after"] = [combine(crit[f"after:{m}:{t}"], weights) for m, t in zip(s["model"], s["task"])]
        s["after10"] = s["after"] / 10
        res = {
            "all": analyse(s),
            "1_unanimous": analyse(s[(s["resolved"] == 1) | (s["votes"] == 0)]),
            "2a_nonsubstantive": analyse(s[(s["resolved"] == 1) | s["nonsub"]]),
            "2b_no_behaviour_flag": analyse(s[(s["resolved"] == 1) | ~s["behav"]]),
            "3_single_file": analyse(s[s["files"] == 1]),
        }
        centred = s.groupby("task")[["after", "log_lines"]].transform(lambda x: x - x.mean())
        res["within_task_spearman_vs_log_lines"] = round(float(stats.spearmanr(centred["after"], centred["log_lines"]).statistic), 3)
        out[name] = res
    (HERE / "results-v6c.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    for name, res in out.items():
        a = res["all"]
        print(name, a["concordance"], a["clogit"], a["size_matched"], "rho", res["within_task_spearman_vs_log_lines"])


if __name__ == "__main__":
    main()
