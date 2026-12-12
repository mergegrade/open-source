#!/usr/bin/env python3
"""V6e analysis (V6E-PREREGISTRATION.md): patch-level scores over every touched source file.

Reads v6e-files.csv, v6e-scores.jsonl (reused rows resolve to v6-scores.jsonl), v6e-groups.csv and V6's
run table; writes results-v6e.json. Same pairs, bootstrap and subsets as V6, V6b and V6d.

    python3 v6e_analyze.py ~/Programming/goodcodebench-data
"""

import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

from v6_analyze import RESAMPLES, SEED, clogit, concordance, informative, load, summarise
from v6b_analyze import judge_flags

HERE = Path(__file__).resolve().parent
KEPT = {"ok", "too_long", "fetch_failed", "apply_failed"}  # source files the run is answerable for
COVERAGE = 0.8
SCORES = ["patch", "patch_mean", "patch_min", "patch_change", "patch_nontest", "patch_group", "file"]
MIN_PASS_TASKS = 50


def resolve_scores(v6e_rows: list[dict], v6_rows: list[dict]) -> dict:
    """key → score for every scored row; a reused row takes V6's score."""
    v6 = {r["key"]: r for r in v6_rows}
    out = {}
    for r in v6e_rows:
        src = v6.get(r["reused"]) if "reused" in r else r
        if src and src.get("status") == "scored" and src.get("score") is not None:
            out[r["key"]] = float(src["score"])
    return out


def wmean(pairs: list[tuple[float, float]]) -> float | None:
    """Weighted mean of (value, weight) pairs, every weight at least 1."""
    if not pairs:
        return None
    w = [max(1.0, float(x[1])) for x in pairs]
    return sum(v * k for (v, _), k in zip(pairs, w)) / sum(w)


def run_scores(files: list[dict], score: dict, groups: list[dict]) -> dict:
    """Patch scores of one run from its file rows (all from one run), the resolved scores and its groups."""
    kept = [f for f in files if f["outcome"] in KEPT]
    changed = sum(int(f["changed_lines"]) for f in kept)
    scored = [f for f in kept if f["outcome"] == "ok" and score.get(f"after:{f['path']}:{f['after_sha256']}") is not None]
    covered = sum(int(f["changed_lines"]) for f in scored)
    out = {"kept_files": len(kept), "scored_files": len(scored), "changed_total": changed,
           "coverage": (covered / changed) if changed else None}
    if not scored:
        return out
    after = {f["path"]: (score[f"after:{f['path']}:{f['after_sha256']}"], int(f["after_lines"] or 0)) for f in scored}
    out["touched_after_lines"] = sum(l for _, l in after.values())
    out["patch"] = wmean(list(after.values()))
    out["patch_mean"] = sum(s for s, _ in after.values()) / len(after)
    out["patch_min"] = min(s for s, _ in after.values())
    change = []
    for f in scored:
        if f["status"] == "added":
            continue
        b = score.get(f"before:{f['old_path'] or f['path']}:{f['before_sha256']}")
        if b is not None:
            a, lines = after[f["path"]]
            change.append((a - b, lines))
    out["patch_change"] = wmean(change)
    nontest = [after[f["path"]] for f in scored if f.get("test") != "1"]
    out["patch_nontest"] = wmean(nontest)
    if all(f.get("route") == "product" for f in kept):
        parts = dict(after)
        for g in groups:
            gs = score.get(f"group:{g['source']}:{g['group_sha256']}")
            members = [g["source"], *g["members"].split()]
            if gs is None or not all(m in parts for m in members):
                continue  # too long as one file: scored separately, as the product does
            for m in members:
                parts.pop(m)
            parts[g["source"]] = (gs, int(g["group_lines"]))
        out["patch_group"] = wmean(list(parts.values()))
    return out


def size_matched(df, value: str) -> dict:
    """V6b's rule on this study's size measures: touched after lines within 10%, changed lines within 2× (or both ≤ 10)."""
    per_task = {}
    for task, g in df.dropna(subset=[value]).groupby("task"):
        rows = list(zip(g["resolved"], g[value], g["touched_after_lines"], g["changed_total"]))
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
                d = r[1] - u[1]
                wins += 1.0 if d > 0 else 0.5 if d == 0 else 0.0
                n += 1
        if n:
            per_task[task] = (wins, n)
    return summarise(per_task)


def fit(df, value: str) -> dict:
    inf = informative(df.dropna(subset=[value])).copy()
    inf["x10"] = inf[value] / 10
    out = {"tasks": int(inf["task"].nunique()), "runs": len(inf)}
    try:
        m = clogit(inf, ["x10", "log_touched", "log_changed"])
        b, e = m.params["x10"], m.bse["x10"]
        out.update(or_per_10=round(math.exp(b), 3), ci=[round(math.exp(b - 1.96 * e), 3), round(math.exp(b + 1.96 * e), 3)], p=float(m.pvalues["x10"]))
    except Exception as err:  # reported, not hidden
        out["error"] = str(err)
    return out


def paired_difference(df, a: str, b: str) -> dict:
    """All-pairs concordance of a minus b on the same pairs (runs with both), bootstrap over tasks."""
    inf = informative(df.dropna(subset=[a, b]))
    ca, cb = concordance(inf, a), concordance(inf, b)
    tasks = sorted(set(ca) & set(cb))
    if not tasks:
        return {"difference": None}

    def diff(pick):
        return (sum(ca[t][0] for t in pick) - sum(cb[t][0] for t in pick)) / sum(ca[t][1] for t in pick)

    rng = random.Random(SEED)
    boots = sorted(diff([rng.choice(tasks) for _ in tasks]) for _ in range(RESAMPLES))
    return {"difference": round(diff(tasks), 4), "ci": [round(boots[int(0.025 * RESAMPLES)], 4), round(boots[int(0.975 * RESAMPLES) - 1], 4)], "tasks": len(tasks)}


def within_rho(df, value: str) -> float | None:
    s = df.dropna(subset=[value])
    if len(s) < 3:
        return None
    c = s.groupby("task")[[value, "log_touched"]].transform(lambda x: x - x.mean())
    return round(float(stats.spearmanr(c[value], c["log_touched"]).statistic), 3)


def reading(primary: dict, diff: dict) -> dict:
    ci = primary.get("ci")
    if not ci:
        verdict = "no fit"
    elif primary["or_per_10"] >= 1.25 and ci[0] > 1 and primary["tasks"] >= MIN_PASS_TASKS:
        verdict = "pass"
    elif ci[0] >= 0.90 and ci[1] <= 1.11:
        verdict = "no effect"
    else:
        verdict = "inconclusive"
    lo = (diff.get("ci") or [None])[0]
    return {"patch": verdict, "better_than_file": lo is not None and lo > 0, "not_worse": lo is not None and lo > -0.03}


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
    df = load(data)
    flags = judge_flags(data)
    for k in ("nonsub", "behav", "files"):
        df[k] = [flags[(m, t)][k] for m, t in zip(df["model"], df["task"])]
    files = list(csv.DictReader(open(HERE / "v6e-files.csv")))
    by_run = defaultdict(list)
    for f in files:
        by_run[(f["model_id"], f["task_id"])].append(f)
    groups = defaultdict(list)
    if (HERE / "v6e-groups.csv").exists():
        for g in csv.DictReader(open(HERE / "v6e-groups.csv")):
            groups[(g["model_id"], g["task_id"])].append(g)
    v6_rows = [json.loads(l) for l in open(HERE / "v6-scores.jsonl")]
    v6e_rows = [json.loads(l) for l in open(HERE / "v6e-scores.jsonl")]
    score = resolve_scores(v6e_rows, v6_rows)

    per = [run_scores(by_run.get((m, t), []), score, groups.get((m, t), [])) for m, t in zip(df["model"], df["task"])]
    for k in ["kept_files", "scored_files", "changed_total", "coverage", "touched_after_lines", *SCORES[:-1]]:
        df[k] = [p.get(k) for p in per]
    df["file"] = df["after"]
    has_patch = df["outcome"] != "no_patch"
    covered = df["coverage"].fillna(0) >= COVERAGE
    s = df[has_patch & covered & df["file"].notna() & df["patch"].notna()].copy()
    s["log_touched"] = np.log(s["touched_after_lines"].clip(lower=1))
    s["log_changed"] = np.log1p(s["changed_total"])

    res = {"coverage": {
        "runs_with_patch": int(has_patch.sum()),
        "left_out_by_coverage": {str(k): int(v) for k, v in Counter(df[has_patch & ~covered]["resolved"]).items()},
        "left_out_no_v6_file_score": int((has_patch & covered & df["file"].isna()).sum()),
        "analysis_runs": len(s), "analysis_tasks": int(s["task"].nunique()),
        "file_outcomes": dict(Counter(f["outcome"] for f in files)),
        "scored_files_per_run": {str(k): int(v) for k, v in sorted(Counter(s["scored_files"]).items())},
        "runs_all_files_scored": int((s["scored_files"] == s["kept_files"]).sum()),
        "group_runs": int(s["patch_group"].notna().sum()),
        "runs_with_a_group": int(sum(1 for m, t in zip(s["model"], s["task"]) if groups.get((m, t)))),
    }}
    res["primary"] = fit(s, "patch")
    res["patch_minus_file"] = paired_difference(s, "patch", "file")
    res["reading"] = reading(res["primary"], res["patch_minus_file"])
    res["scores"] = {v: {"concordance": summarise(concordance(informative(s.dropna(subset=[v])), v)),
                         "size_matched": size_matched(informative(s), v), "clogit": fit(s, v), "within_task_rho": within_rho(s, v)}
                     for v in SCORES}
    res["subsets"] = {name: {"patch": summarise(concordance(informative(sub), "patch")), "file": summarise(concordance(informative(sub), "file")),
                             "patch_minus_file": paired_difference(sub, "patch", "file"), "patch_clogit": fit(sub, "patch"),
                             "patch_change": summarise(concordance(informative(sub.dropna(subset=["patch_change"])), "patch_change"))}
                      for name, sub in subsets(s).items()}
    (HERE / "results-v6e.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
