#!/usr/bin/env python3
"""E2 (E2-PREREGISTRATION.md): direct before/after comparison against the V6 whole-file score.

    uv run --with statsmodels --with pandas --with scipy python3 e2_analyze.py ~/Programming/goodcodebench-data <frozen engine>
    → results-e2.json, results-e2.md

Every number here comes from e2-scores.jsonl. The setup check and the dev phase are summarised for
every engine in the file; the primary analysis uses only test-phase rows of the frozen engine.
"""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from v6_analyze import RESAMPLES, SEED, clogit, concordance, informative, load, scored, summarise
from v6b_analyze import analyse, judge_flags
from v6d_analyze import paired_difference, subsets

HERE = Path(__file__).resolve().parent
CRITERIA = ["cohesion", "analysability", "naming", "error_handling", "types", "testability", "comments", "dead_code"]
BAND, CHECK_CRITERION, CHECK_WEIGHTED = 0.10, 0.25, 0.10
MIN_CONSISTENCY, PASS_OR = 0.60, 1.25


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in open(path) if line.strip()]


def change_class(w: float) -> int:
    return -1 if w < -BAND else 1 if w > BAND else 0


def check_passes(row: dict) -> bool:
    """A setup-check row passes when the judge sees no change between two identical files."""
    if row.get("status") != "scored" or row.get("weighted") is None or not row.get("criteria"):
        return False
    return abs(row["weighted"]) <= CHECK_WEIGHTED and all(abs(v) <= CHECK_CRITERION for v in row["criteria"].values())


def pair_orders(rows: list[dict]) -> pd.DataFrame:
    """One row per run with both orders' weighted change; identical files count as 0 in both orders."""
    by_key: dict = {}
    for r in rows:
        by_key.setdefault(r["key"], {})[r["order"]] = r
    out = []
    for key, orders in by_key.items():
        rec = {"key": key, "model": key.split(":", 1)[0], "task": key.split(":", 1)[1]}
        usable = True
        for order in ("before_first", "after_first"):
            r = orders.get(order)
            ok = r is not None and r.get("status") in ("scored", "identical") and r.get("weighted") is not None
            usable &= ok
            rec[order] = r["weighted"] if ok else None
            for c in CRITERIA:
                crit = (r or {}).get("criteria") or {}
                rec[f"{order}:{c}"] = crit.get(c, 0.0 if ok and r.get("status") == "identical" else None)
        rec["both"] = usable
        rec["identical"] = all((orders.get(o) or {}).get("status") == "identical" for o in ("before_first", "after_first"))
        out.append(rec)
    df = pd.DataFrame(out)
    if df.empty:
        return df
    df["e2"] = (df["before_first"] + df["after_first"]) / 2
    for c in CRITERIA:
        df[f"e2:{c}"] = (df[f"before_first:{c}"] + df[f"after_first:{c}"]) / 2
    return df


def order_consistency(df: pd.DataFrame) -> dict:
    """Share of non-identical runs whose two orders put the change in the same class."""
    d = df[df["both"] & ~df["identical"]]
    if d.empty:
        return {"consistency": None, "runs": 0}
    same = [change_class(a) == change_class(b) for a, b in zip(d["before_first"], d["after_first"])]
    return {"consistency": round(float(np.mean(same)), 4), "runs": len(d)}


def position_bias(df: pd.DataFrame) -> dict:
    """Mean of (before_first − after_first) weighted change, bootstrap over tasks."""
    d = df[df["both"] & ~df["identical"]]
    if d.empty:
        return {"mean": None}
    gaps = (d["before_first"] - d["after_first"]).groupby(d["task"]).apply(list).to_dict()
    tasks = sorted(gaps)

    def mean(pick):
        values = [v for t in pick for v in gaps[t]]
        return float(np.mean(values))

    rng = random.Random(SEED)
    boots = sorted(mean([rng.choice(tasks) for _ in tasks]) for _ in range(RESAMPLES))
    return {"mean": round(mean(tasks), 4), "ci": [round(boots[int(0.025 * RESAMPLES)], 4), round(boots[int(0.975 * RESAMPLES) - 1], 4)], "runs": len(d), "tasks": len(tasks)}


def pooled_within_sd(df: pd.DataFrame, col: str) -> float:
    centred = df[col] - df.groupby("task")[col].transform("mean")
    dof = len(df) - df["task"].nunique()
    return float(math.sqrt((centred ** 2).sum() / dof)) if dof > 0 else float("nan")


def beyond_size(inf: pd.DataFrame, col: str) -> dict:
    """Conditional logit, OR per pooled within-task SD of col, adjusted for file length and patch size."""
    d = inf.copy()
    sd = pooled_within_sd(d, col)
    if not sd or math.isnan(sd):
        return {"error": "no within-task spread"}
    d["z"] = d[col] / sd
    try:
        fit = clogit(d, ["z", "log_lines", "log_changed"])
    except Exception as err:  # reported, not hidden
        return {"error": str(err)}
    b, e = fit.params["z"], fit.bse["z"]
    orr, lo, hi = math.exp(b), math.exp(b - 1.96 * e), math.exp(b + 1.96 * e)
    return {"or_per_sd": round(orr, 3), "ci": [round(lo, 3), round(hi, 3)], "p": float(fit.pvalues["z"]), "sd": round(sd, 4),
            "pass": bool(orr >= PASS_OR and lo > 1)}


def phase_summary(rows: list[dict], data_runs: pd.DataFrame) -> dict:
    df = pair_orders(rows)
    if df.empty:
        return {"runs": 0}
    out = {"runs": len(df), "both_orders": int(df["both"].sum()), "identical": int(df["identical"].sum()),
           "order_consistency": order_consistency(df), "position_bias": position_bias(df)}
    merged = data_runs.merge(df[df["both"]][["model", "task", "e2"]], on=["model", "task"])
    if not merged.empty:
        out["concordance_e2"] = summarise(concordance(informative(merged), "e2"))
        out["concordance_v6_file_same_runs"] = summarise(concordance(informative(merged), "after"))
    return out


def reading(comparison: dict, size: dict) -> str:
    ci = comparison.get("ci")
    better = ci is not None and ci[0] > 0
    passes = bool(size.get("pass"))
    if better and passes:
        return "better grader"
    if passes:
        return "size-robust but not better"
    return "no gain"


def comparison_label(ci) -> str:
    if ci is None:
        return "no pairs"
    return "better" if ci[0] > 0 else "not worse" if ci[0] > -0.03 else "worse"


def main() -> None:
    data = Path(sys.argv[1]).expanduser()
    frozen = sys.argv[2]
    rows = read_rows(HERE / "e2-scores.jsonl")
    df = load(data)
    flags = judge_flags(data)
    for k in ("nonsub", "behav", "files"):
        df[k] = [flags[(m, t)][k] for m, t in zip(df["model"], df["task"])]
    s = scored(df)
    s["log_lines"] = np.log(s["after_lines"].clip(lower=1))
    s["log_changed"] = np.log1p(s["changed"])

    out: dict = {"frozen_engine": frozen, "input_tokens": int(sum(r.get("inputTokens") or 0 for r in rows))}
    out["check"] = {}
    for engine in sorted({r["engine"] for r in rows if r["phase"] == "check"}):
        chk = [r for r in rows if r["phase"] == "check" and r["engine"] == engine]
        # Amendment 1: too_large rows (drawn before the amendment) are reported apart; the rule is 27 of the 30 scored.
        fit = [r for r in chk if r.get("status") != "too_large"]
        out["check"][engine] = {"rows": len(fit), "passed": sum(check_passes(r) for r in fit),
                                "too_large_before_amendment": len(chk) - len(fit)}
    out["dev"] = {engine: phase_summary([r for r in rows if r["phase"] == "dev" and r["engine"] == engine], s)
                  for engine in sorted({r["engine"] for r in rows if r["phase"] == "dev"})}

    test_rows = [r for r in rows if r["phase"] == "test" and r["engine"] == frozen]
    dev_tasks = {r["key"].split(":", 1)[1] for r in rows if r["phase"] in ("check", "dev")}
    pairs = pair_orders(test_rows)
    test_tasks = set(pairs["task"]) if not pairs.empty else set()
    assert not (test_tasks & dev_tasks), "a dev task appears in the test phase"
    t = s[s["task"].isin(test_tasks)].copy()
    t = t.merge(pairs[pairs["both"]][["model", "task", "e2"] + [f"e2:{c}" for c in CRITERIA]], on=["model", "task"], how="left")
    out["test"] = {"v6_scored_runs_in_test_tasks": len(t), "without_both_orders": int(t["e2"].isna().sum()),
                   "order_consistency": order_consistency(pairs), "position_bias": position_bias(pairs)}
    t = t[t["e2"].notna()].copy()
    t["file"] = t["after"]
    inf = informative(t)
    out["test"].update(runs=len(t), informative_tasks=int(inf["task"].nunique()), informative_runs=len(inf))

    out["primary"] = {
        "concordance_e2": summarise(concordance(inf, "e2")),
        "concordance_v6_file": summarise(concordance(inf, "file")),
        "e2_minus_file": paired_difference(t, "e2", "file"),
        "beyond_size_e2": beyond_size(inf, "e2"),
        "beyond_size_v6_file": beyond_size(inf, "file"),
    }
    p = out["primary"]
    p["comparison"] = comparison_label(p["e2_minus_file"].get("ci"))
    p["reading"] = reading(p["e2_minus_file"], p["beyond_size_e2"])

    sec: dict = {}
    as_after = t.copy()
    as_after["after"] = as_after["e2"]
    as_after["after10"] = as_after["e2"] / pooled_within_sd(inf, "e2")  # analyse's "or_per_10" is per within-task SD here
    sec["subsets"] = {name: analyse(sub) for name, sub in subsets(as_after).items()}
    sec["subsets_e2_minus_file"] = {name: paired_difference(sub, "e2", "file") for name, sub in subsets(t).items()}
    sec["per_criterion"] = {c: summarise(concordance(inf, f"e2:{c}")) for c in CRITERIA}
    centred = t.groupby("task")[["e2", "log_lines"]].transform(lambda x: x - x.mean())
    sec["within_task_spearman_vs_log_lines"] = round(float(stats.spearmanr(centred["e2"], centred["log_lines"]).statistic), 3)
    sec["e1_moved_code"] = "not part of this script; added by amendment once E1 has finished"
    out["secondary"] = sec

    (HERE / "results-e2.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    (HERE / "results-e2.md").write_text(render(out))
    print(json.dumps({"check": out["check"], "primary": out["primary"]}, indent=1, default=str))


def render(out: dict) -> str:
    p, t = out["primary"], out["test"]
    lines = ["# E2 results: direct before/after comparison", "",
             f"Frozen engine `{out['frozen_engine']}`. Test tasks only; generated by `e2_analyze.py`.", "",
             f"- Runs with both orders: {t['runs']} ({t['informative_tasks']} informative tasks); without both orders: {t['without_both_orders']}",
             f"- Order consistency: {t['order_consistency']}", f"- Position bias (before_first − after_first): {t['position_bias']}", "",
             "| | concordance | CI | pairs |", "|---|---|---|---|"]
    for name in ("concordance_e2", "concordance_v6_file"):
        c = p[name]
        lines.append(f"| {name} | {c['concordance']} | {c.get('ci')} | {c['pairs']} |")
    lines += ["", f"- E2 − file: {p['e2_minus_file']} → **{p['comparison']}**",
              f"- Beyond size, E2: {p['beyond_size_e2']}", f"- Beyond size, V6 file: {p['beyond_size_v6_file']}", "",
              f"**Reading: {p['reading']}**", "", "## Setup check and dev phase", "",
              f"- Check: {out['check']}"]
    for engine, d in out["dev"].items():
        lines.append(f"- Dev `{engine}`: consistency {d.get('order_consistency')}, E2 {d.get('concordance_e2')}, V6 {d.get('concordance_v6_file_same_runs')}")
    lines += ["", "## Secondary (no decision)", "", "```json", json.dumps(out["secondary"], indent=1, default=str), "```", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
