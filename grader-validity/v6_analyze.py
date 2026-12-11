#!/usr/bin/env python3
"""V6 analysis (V6-GCB-PREREGISTRATION.md with Amendment 1).

    uv run --with statsmodels --with pandas python3 v6_analyze.py ~/Programming/goodcodebench-data
    → results-v6.json and printed tables

Reads v6-runs.csv, v6-scores.jsonl and, from the data folder, the per-judge verdicts and Lizard deltas
(gate1_1269_runs.jsonl.gz; only aggregates are written out).
"""

import csv
import gzip
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.discrete.conditional_models import ConditionalLogit

HERE = Path(__file__).resolve().parent
SEED, RESAMPLES = 20261215, 2000
DELTAS = ["cc_max_delta", "cc_mean_delta", "nloc_max_delta", "dup_ratio_delta"]
CATEGORIES = ["modularity", "api_design", "duplication", "complexity"]


def load(data: Path) -> pd.DataFrame:
    runs = {(r["model_id"], r["task_id"]): r for r in csv.DictReader(open(HERE / "v6-runs.csv"))}
    scores = {}
    for line in open(HERE / "v6-scores.jsonl"):
        row = json.loads(line)
        scores[row["key"]] = row
    meta = {(r["model_id"], r["task_id"]): r for r in (json.loads(l) for l in gzip.open(data / "gate1_1269_runs.jsonl.gz", "rt"))}
    out = []
    for key, r in runs.items():
        m = meta[key]
        after = scores.get(f"after:{key[0]}:{key[1]}")
        before = scores.get(f"before:{key[1]}")
        rec = {
            "model": key[0], "task": key[1], "language": r["language"], "category": r["category"],
            "outcome": r["outcome"], "resolved": int(r["resolved"]), "votes": int(r["votes"]),
            "after_status": after["status"] if after else None,
            "after": after.get("score") if after else None,
            "before": before.get("score") if before else None,
            "after_lines": int(r["after_lines"]) if r["after_lines"] else None,
            "changed": int(r["changed_lines"]) if r["changed_lines"] else 0,
            "product_path": after is not None and after.get("languageName") is None,
            "included": bool((m.get("axis3") or {}).get("included")),
        }
        for d in DELTAS:
            rec[d] = (m.get("axis3") or {}).get(d) if rec["included"] else None
        for judge, v in m["judges"].items():
            rec[f"pass:{judge}"] = int(v.get("passed") is True)
            rec[f"quality:{judge}"] = v.get("quality_score_1_to_5")
        out.append(rec)
    return pd.DataFrame(out)


def scored(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df["after_status"] == "scored") & df["after"].notna()].copy()


def informative(df: pd.DataFrame, label: str = "resolved") -> pd.DataFrame:
    g = df.groupby("task")[label].agg(["min", "max"])
    keep = g[g["min"] != g["max"]].index
    return df[df["task"].isin(keep)]


def clogit(df: pd.DataFrame, cols: list[str]):
    x = df[cols].astype(float)
    return ConditionalLogit(df["resolved"].astype(float), x, groups=df["task"]).fit(disp=0)


def concordance(df: pd.DataFrame, value: str, label: str = "resolved", higher_better: bool = True):
    """Share of (better, worse) pairs of the same task where the better-labelled run has the higher value (ties ½)."""
    per_task = {}
    for task, g in df.dropna(subset=[value]).groupby("task"):
        rows = list(zip(g[label], g[value]))
        wins = n = 0.0
        for i, (li, vi) in enumerate(rows):
            for lj, vj in rows[i + 1:]:
                if li == lj:
                    continue
                (lb, vb), (lw, vw) = ((li, vi), (lj, vj)) if li > lj else ((lj, vj), (li, vi))
                diff = (vb - vw) if higher_better else (vw - vb)
                wins += 1.0 if diff > 0 else 0.5 if diff == 0 else 0.0
                n += 1
        if n:
            per_task[task] = (wins, n)
    return per_task


def summarise(per_task: dict) -> dict:
    if not per_task:
        return {"concordance": None, "pairs": 0, "tasks": 0}
    tasks = list(per_task)
    point = sum(w for w, _ in per_task.values()) / sum(n for _, n in per_task.values())
    rng = random.Random(SEED)
    boots = []
    for _ in range(RESAMPLES):
        pick = [per_task[rng.choice(tasks)] for _ in tasks]
        n = sum(p[1] for p in pick)
        boots.append(sum(p[0] for p in pick) / n if n else float("nan"))
    boots.sort()
    return {"concordance": round(point, 4), "ci": [round(boots[int(0.025 * RESAMPLES)], 4), round(boots[int(0.975 * RESAMPLES) - 1], 4)],
            "pairs": int(sum(n for _, n in per_task.values())), "tasks": len(tasks)}


def main() -> None:
    data = Path(sys.argv[1]).expanduser()
    df = load(data)
    res: dict = {"counts": {
        "runs": len(df),
        "by_outcome": {f"{o}|resolved={r}": int(n) for (o, r), n in df.groupby(["outcome", "resolved"]).size().items()},
        "after_status": df["after_status"].value_counts(dropna=False).rename(str).to_dict(),
    }}
    s = scored(df)
    s["after10"] = s["after"] / 10
    s["log_lines"] = np.log(s["after_lines"].clip(lower=1))
    s["log_changed"] = np.log1p(s["changed"])
    inf = informative(s)
    res["counts"].update(scored=len(s), informative_tasks=int(inf["task"].nunique()), informative_runs=len(inf),
                         resolved_scored=int(s["resolved"].sum()))

    base = ["after10", "log_lines", "log_changed"]
    fit = clogit(inf, base)
    beta, se = fit.params["after10"], fit.bse["after10"]
    orr, lo, hi = math.exp(beta), math.exp(beta - 1.96 * se), math.exp(beta + 1.96 * se)
    n_tasks = inf["task"].nunique()
    if n_tasks < 50:
        verdict = "no verdict (fewer than 50 informative tasks)"
    elif orr >= 1.25 and lo > 1:
        verdict = "pass"
    elif lo >= 0.90 and hi <= 1.11:
        verdict = "no effect"
    else:
        verdict = "inconclusive"
    res["primary"] = {"odds_ratio_per_10": round(orr, 3), "ci": [round(lo, 3), round(hi, 3)], "p": float(fit.pvalues["after10"]),
                      "coef": {k: round(float(v), 4) for k, v in fit.params.items()}, "verdict": verdict}

    sec: dict = {}
    sec["1_concordance_after"] = summarise(concordance(inf, "after"))
    s["delta"] = s["after"] - s["before"]
    sec["1b_concordance_delta"] = summarise(concordance(informative(s), "delta"))
    static = {}
    for d in DELTAS:
        static[d] = summarise(concordance(informative(s), d, higher_better=False))
    static["fewer_lines_after"] = summarise(concordance(informative(s), "after_lines", higher_better=False))
    sec["2_static"] = static
    both = inf.dropna(subset=DELTAS)
    both = informative(both)
    if both["task"].nunique() >= 5:
        f0 = clogit(both, ["log_lines", "log_changed"] + DELTAS)
        f1 = clogit(both, base + DELTAS)
        lr = 2 * (f1.llf - f0.llf)
        sec["2_lr_beyond_static"] = {"tasks": int(both["task"].nunique()), "runs": len(both), "lr": round(lr, 3),
                                     "p": float(stats.chi2.sf(lr, 1)), "or_per_10": round(math.exp(f1.params["after10"]), 3)}
    sec["3_votes"] = summarise(concordance(informative(s, "votes"), "after", label="votes"))
    by_path = {}
    for name, part in (("product (TS/JS)", s[s["product_path"]]), ("research path", s[~s["product_path"]])):
        by_path[name] = summarise(concordance(informative(part), "after"))
    sec["4_path"] = by_path
    sec["4_category"] = {c: summarise(concordance(informative(s[s["category"] == c]), "after")) for c in sorted(s["category"].unique())}
    sec["4_language"] = {l: summarise(concordance(informative(s[s["language"] == l]), "after")) for l in sorted(s["language"].unique())}
    mf = pd.get_dummies(inf["model"], prefix="m", drop_first=True, dtype=float)
    fm = ConditionalLogit(inf["resolved"].astype(float), pd.concat([inf[base].astype(float), mf], axis=1), groups=inf["task"]).fit(disp=0)
    b, e = fm.params["after10"], fm.bse["after10"]
    sec["5_model_fixed_effects"] = {"odds_ratio_per_10": round(math.exp(b), 3), "ci": [round(math.exp(b - 1.96 * e), 3), round(math.exp(b + 1.96 * e), 3)]}
    judges = [c.split(":", 1)[1] for c in s.columns if c.startswith("pass:")]
    sec["A1_per_judge"] = {}
    for j in judges:
        sec["A1_per_judge"][j] = {
            "passed": summarise(concordance(informative(s, f"pass:{j}"), "after", label=f"pass:{j}")),
            "quality": summarise(concordance(informative(s.dropna(subset=[f"quality:{j}"]), f"quality:{j}"), "after", label=f"quality:{j}")),
        }
    res["secondary"] = sec

    rows = [json.loads(l) for l in open(HERE / "v6-scores.jsonl")]
    ok = [r for r in rows if r.get("status") == "scored"]
    res["cost"] = {"calls": len(rows), "scored": len(ok), "input_tokens": int(sum(r.get("inputTokens") or 0 for r in ok)),
                   "engine_ms_sum": int(sum(r.get("ms") or 0 for r in ok)),
                   "first_at": min(r["at"] for r in rows), "last_at": max(r["at"] for r in rows)}
    (HERE / "results-v6.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
