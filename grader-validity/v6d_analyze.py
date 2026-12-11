#!/usr/bin/env python3
"""V6d (V6D-PREREGISTRATION.md): changed-code scores against the V6 file score.

    uv run --with statsmodels --with pandas --with scipy python3 v6d_analyze.py ~/Programming/goodcodebench-data
    → results-v6d.json and printed tables
"""
import json
import random
import sys
from pathlib import Path

import numpy as np
from scipy import stats

from v6_analyze import RESAMPLES, SEED, concordance, informative, load, scored
from v6b_analyze import analyse, judge_flags
from v6c_analyze import LLM, combine

HERE = Path(__file__).resolve().parent
VARIANTS = ["file", "change", "excerpt"]


def criteria_by_key() -> dict:
    out = {}
    for line in open(HERE / "v6-scores.jsonl"):
        row = json.loads(line)
        if row.get("criteria"):
            out[f"file:{row['key']}"] = row["criteria"]
    for line in open(HERE / "v6d-scores.jsonl"):
        row = json.loads(line)
        if row.get("variant") in ("change", "excerpt") and row.get("status") == "scored" and row.get("criteria"):
            out[row["key"]] = row["criteria"]
    return out


def paired_difference(sub, a: str, b: str) -> dict:
    """Concordance of score a minus score b on the same pairs, bootstrap over tasks."""
    inf = informative(sub)
    ca, cb = concordance(inf, a), concordance(inf, b)
    tasks = sorted(set(ca) & set(cb))
    if not tasks:
        return {"difference": None}

    def diff(pick):
        wa = sum(ca[t][0] for t in pick)
        wb = sum(cb[t][0] for t in pick)
        n = sum(ca[t][1] for t in pick)
        return (wa - wb) / n

    rng = random.Random(SEED)
    boots = sorted(diff([rng.choice(tasks) for _ in tasks]) for _ in range(RESAMPLES))
    return {"difference": round(diff(tasks), 4), "ci": [round(boots[int(0.025 * RESAMPLES)], 4), round(boots[int(0.975 * RESAMPLES) - 1], 4)], "tasks": len(tasks)}


def subsets(s) -> dict:
    return {
        "all": s,
        "1_unanimous": s[(s["resolved"] == 1) | (s["votes"] == 0)],
        "2a_nonsubstantive": s[(s["resolved"] == 1) | s["nonsub"]],
        "2b_no_behaviour_flag": s[(s["resolved"] == 1) | ~s["behav"]],
        "3_single_file": s[s["files"] == 1],
    }


def main() -> None:
    data = Path(sys.argv[1]).expanduser()
    crit = criteria_by_key()
    df = load(data)
    flags = judge_flags(data)
    for k in ("nonsub", "behav", "files"):
        df[k] = [flags[(m, t)][k] for m, t in zip(df["model"], df["task"])]
    base = scored(df)
    keys = [f"after:{m}:{t}" for m, t in zip(base["model"], base["task"])]
    have = [all(f"{v}:{k}" in crit for v in VARIANTS) for k in keys]
    dropped = int(len(base) - sum(have))
    base = base[have].copy()
    base["log_lines"] = np.log(base["after_lines"].clip(lower=1))
    base["log_changed"] = np.log1p(base["changed"])
    for v in VARIANTS:
        base[v] = [combine(crit[f"{v}:after:{m}:{t}"], LLM) for m, t in zip(base["model"], base["task"])]
    out = {"runs": len(base), "dropped_not_scored_in_every_variant": dropped}
    for v in VARIANTS:
        s = base.copy()
        s["after"], s["after10"] = s[v], s[v] / 10
        res = {name: analyse(sub) for name, sub in subsets(s).items()}
        centred = s.groupby("task")[["after", "log_lines"]].transform(lambda x: x - x.mean())
        res["within_task_spearman_vs_log_lines"] = round(float(stats.spearmanr(centred["after"], centred["log_lines"]).statistic), 3)
        out[v] = res
    out["paired"] = {f"{v}_minus_file": {name: paired_difference(sub, v, "file") for name, sub in subsets(base).items()} for v in ("change", "excerpt")}
    (HERE / "results-v6d.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    for v in VARIANTS:
        a = out[v]["all"]
        print(v, a["concordance"], a["clogit"], a["size_matched"], "rho", out[v]["within_task_spearman_vs_log_lines"])
    print(json.dumps(out["paired"], indent=1))


if __name__ == "__main__":
    main()
