#!/usr/bin/env python3
"""M analysis (M-PREREGISTRATION.md). Standard library only; reads the committed CSV/JSONL files.

    python3 m_analyze.py            → results-m.json (and a short printout)

Primary:
  M1 detection on E1's S1 splits (recall of split-out) and zero flags on single-file controls
  M2 precision on reviewed real-PR moves
  M3 group score of the S1 split vs the original (equivalence ±0.5 mean, 90% CI inside ±1)
  M4 group score of cleanup-then-split vs the cleanup alone (same bars, n ≥ 20)
  M5 H10 again: cleanup − S1 group over T2's files, 95% CI lower bound > 0
"""
import csv
import json
import math
import os
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Amendment 1: M_TAG=a1 reads m-detect-a1.csv, m-prs-a1.csv, m-review-a1.csv and writes results-m-a1.json.
TAG = f"-{os.environ['M_TAG']}" if os.environ.get("M_TAG") else ""
SEED = 20261219
B = 10000


def rows(name):
    p = HERE / name
    if not p.exists():
        return []
    if name.endswith(".jsonl"):
        return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def truthy(v):
    return str(v).lower() == "true"


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def boot(xs, level=0.95, seed=SEED):
    if len(xs) < 2:
        return [None, None]
    rnd = random.Random(seed)
    ms = sorted(mean([xs[rnd.randrange(len(xs))] for _ in xs]) for _ in range(B))
    lo = ms[int((1 - level) / 2 * B)]
    hi = ms[int((1 + level) / 2 * B) - 1]
    return [round(lo, 3), round(hi, 3)]


def wilson(k, n, z=1.96):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def equivalence(xs, bar_mean=0.5, bar_ci=1.0):
    m = mean(xs)
    ci90 = boot(xs, 0.90)
    ok = m is not None and abs(m) <= bar_mean and ci90[0] is not None and -bar_ci <= ci90[0] and ci90[1] <= bar_ci
    return {"n": len(xs), "mean": round(m, 3) if m is not None else None, "ci95": boot(xs), "ci90": ci90, "pass": bool(ok)}


def scores_by(rows_, version_key="version"):
    out = {}
    for r in rows_:
        if r.get("status") == "scored":
            out[(r["id"], r[version_key])] = r
    return out


def detection():
    det = rows(f"m-detect{TAG}.csv")
    by = defaultdict(list)
    for r in det:
        by[r["case"]].append(r)
    mutual = {r["id"]: r["mutual"] for r in rows("c1-labels.csv")}
    out = {}
    for case, rs in sorted(by.items()):
        out[case] = {"n": len(rs), "flagged": sum(truthy(r["flagged"]) for r in rs), "split_out": sum(truthy(r["split_out"]) for r in rs)}
    s1 = by.get("S1", [])
    k = sum(truthy(r["split_out"]) for r in s1)
    controls = sum(out.get(c, {}).get("flagged", 0) for c in ("N1", "N2", "P1", "clean"))
    out["M1"] = {
        "recall": round(k / len(s1), 4) if s1 else None, "k": k, "n": len(s1), "wilson": wilson(k, len(s1)),
        "control_flags": controls,
        "pass": bool(s1) and k / len(s1) >= 0.95 and controls == 0,
    }
    for label in ("yes", "no"):
        sub = [r for r in s1 if mutual.get(r["id"]) == label]
        out[f"S1_mutual_{label}"] = {"n": len(sub), "split_out": sum(truthy(r["split_out"]) for r in sub)}
    for case in ("S1N", "S1P", "CS"):
        rs = by.get(case, [])
        out[f"{case}_recall"] = round(sum(truthy(r["split_out"]) for r in rs) / len(rs), 4) if rs else None
    return out


def precision():
    rev = rows(f"m-review{TAG}.csv")
    n = len(rev)
    k = sum(r["verdict"] == "true" for r in rev)
    lo = wilson(k, n)[0]
    if n == 0:
        ok = False
    elif n < 20:
        ok = n - k <= 1
    else:
        ok = k / n >= 0.95 and lo is not None and lo >= 0.90
    return {"reviewed": n, "true": k, "share": round(k / n, 4) if n else None, "wilson": wilson(k, n), "pass": bool(ok)}


def prevalence():
    prs = rows(f"m-prs{TAG}.csv")
    out = {"prs": len(prs), "by_status": defaultdict(int), "groups": {}}
    for r in prs:
        out["by_status"][r["status"]] += 1
    ok = [r for r in prs if r["status"] == "ok"]
    for g in sorted({r["group"] for r in ok}) + ["all"]:
        sub = ok if g == "all" else [r for r in ok if r["group"] == g]
        f = sum(truthy(r["flagged"]) for r in sub)
        s = sum(truthy(r["split_out"]) for r in sub)
        out["groups"][g] = {"n": len(sub), "flagged": f, "flagged_share": round(f / len(sub), 4) if sub else None, "wilson": wilson(f, len(sub)),
                            "split_out": s, "split_out_share": round(s / len(sub), 4) if sub else None}
    out["by_status"] = dict(out["by_status"])
    return out


def group_scores():
    e1 = scores_by(rows("e1-scores.jsonl"))
    t2 = scores_by(rows("t2-scores.jsonl"))
    m = scores_by([r for r in rows("m-scores.jsonl") if r.get("version") in ("S1_group", "CS_group", "original_check")])
    out = {}
    # Engine check: local rescoring of the first 10 originals vs E1's production scores.
    diffs = [abs(m[(i, "original_check")]["score"] - e1[(i, "original")]["score"]) for (i, v) in m if v == "original_check" and (i, "original") in e1]
    out["engine_check"] = {"n": len(diffs), "within_0.1": sum(d <= 0.1 + 1e-9 for d in diffs), "pass": len(diffs) == 10 and all(d <= 0.1 + 1e-9 for d in diffs)}
    # M3: S1 group vs original.
    ids = sorted({i for (i, v) in m if v == "S1_group"})
    d_group = {i: m[(i, "S1_group")]["score"] - e1[(i, "original")]["score"] for i in ids if (i, "original") in e1}
    out["M3"] = equivalence(list(d_group.values()))
    # Secondary: today's line-weighted S1 change on the same files, paired with the group change.
    weighted = {}
    for i in d_group:
        a, b, o = e1.get((i, "S1_main")), e1.get((i, "S1_part")), e1[(i, "original")]
        if a and b:
            weighted[i] = (a["score"] * a["lines"] + b["score"] * b["lines"]) / (a["lines"] + b["lines"]) - o["score"]
    paired = [weighted[i] - d_group[i] for i in weighted]
    out["S1_weighted_minus_group"] = {"n": len(paired), "mean": round(mean(paired), 3) if paired else None, "ci95": boot(paired)}
    n2 = [d_group[i] - (e1[(i, "N2")]["score"] - e1[(i, "original")]["score"]) for i in d_group if (i, "N2") in e1]
    out["S1_group_minus_N2"] = {"n": len(n2), "mean": round(mean(n2), 3) if n2 else None, "ci95": boot(n2)}
    # M4: cleanup-then-split group vs the cleanup alone.
    cs = [m[(i, "CS_group")]["score"] - t2[(i, "clean")]["score"] for (i, v) in m if v == "CS_group" and (i, "clean") in t2]
    m4 = equivalence(cs)
    m4["tested"] = len(cs) >= 20
    m4["pass"] = m4["pass"] and m4["tested"]
    out["M4"] = m4
    # M5: cleanup − S1 group over T2's files (both against the same original).
    t2_ids = sorted({i for (i, v) in t2 if v == "clean"})
    d5 = [t2[(i, "clean")]["score"] - m[(i, "S1_group")]["score"] for i in t2_ids if (i, "S1_group") in m]
    ci = boot(d5)
    out["M5"] = {"n": len(d5), "mean": round(mean(d5), 3) if d5 else None, "ci95": ci, "pass": ci[0] is not None and ci[0] > 0}
    return out


def real_prs():
    m = [r for r in rows("m-scores.jsonl") if r.get("version") in ("base_A", "head_A", "head_B", "group") and r.get("status") == "scored"]
    by = defaultdict(dict)
    for r in m:
        by[r["id"]].setdefault(r["version"], []).append(r)
    cur, grp = [], []
    for i, v in by.items():
        if not all(k in v for k in ("base_A", "head_A", "head_B", "group")):
            continue
        heads = v["head_A"] + v["head_B"]
        lines = sum(h["lines"] for h in heads)
        weighted = sum(h["score"] * h["lines"] for h in heads) / lines if lines else None
        base = v["base_A"][0]["score"]
        if weighted is None:
            continue
        cur.append(weighted - base)
        grp.append(v["group"][0]["score"] - base)
    diff = [c - g for c, g in zip(cur, grp)]
    return {"groups": len(cur), "current_mean": round(mean(cur), 3) if cur else None, "group_mean": round(mean(grp), 3) if grp else None,
            "current_minus_group": {"mean": round(mean(diff), 3) if diff else None, "ci95": boot(diff)}}


def gcb():
    det = {(r["model_id"], r["task_id"]): r for r in rows("m-gcb.csv")}
    runs = [r for r in rows("v6-runs.csv") if (r["model_id"], r["task_id"]) in det]
    if not runs:
        return None
    out = {"patches": len(runs), "flagged": sum(truthy(det[(r["model_id"], r["task_id"])]["flagged"]) for r in runs),
           "moved_from_reviewed": sum(int(det[(r["model_id"], r["task_id"])]["moved_from_reviewed"]) > 0 for r in runs)}
    for flag in (True, False):
        sub = [r for r in runs if truthy(det[(r["model_id"], r["task_id"])]["flagged"]) == flag]
        out[f"approved_share_{'flagged' if flag else 'not_flagged'}"] = round(mean([int(r["resolved"]) for r in sub]), 4) if sub else None
    # Within-task pairs (approved vs not) on the after-file score: agreement when neither run moved code, and when either did.
    sc = {r["key"]: r for r in rows("v6-scores.jsonl") if r.get("status") == "scored"}
    by_task = defaultdict(list)
    for r in runs:
        s = sc.get(f"after:{r['model_id']}:{r['task_id']}")
        if s:
            by_task[r["task_id"]].append((int(r["resolved"]), s["score"], truthy(det[(r["model_id"], r["task_id"])]["flagged"])))
    agree = {"neither": [0, 0], "either": [0, 0]}
    for runs_ in by_task.values():
        for a in runs_:
            for b in runs_:
                if a[0] == 1 and b[0] == 0:
                    k = "either" if a[2] or b[2] else "neither"
                    agree[k][0] += 1 if a[1] > b[1] else 0.5 if a[1] == b[1] else 0
                    agree[k][1] += 1
    for k, (x, n) in agree.items():
        out[f"pair_agreement_{k}"] = {"pairs": n, "share": round(x / n, 4) if n else None}
    return out


def pr_precision():
    """Secondary (amendment 1): a PR counts as right when every reviewed move of it is a true move."""
    by = defaultdict(list)
    for r in rows(f"m-review{TAG}.csv"):
        by[(r["repo"], r["pr"])].append(r["verdict"] == "true")
    k = sum(all(v) for v in by.values())
    return {"prs": len(by), "all_true": k, "share": round(k / len(by), 4) if by else None, "wilson": wilson(k, len(by))}


def old_recheck():
    """Secondary (amendment 1): the round 1–2 moves reviewed before, and which the amended detector still flags."""
    new = {(r["repo"], r["pr"], r["from"], r["to"]) for r in rows("m-moves-a1-old.csv")}
    rev = rows("m-review.csv")
    kept = [r for r in rev if (r["repo"], r["pr"], r["from"], r["to"]) in new]
    k = sum(r["verdict"] == "true" for r in kept)
    return {"reviewed_before": len(rev), "still_flagged": len(kept), "true_among_kept": k,
            "true_dropped": sum(r["verdict"] == "true" for r in rev) - k,
            "new_moves_not_reviewed_before": len(new - {(r["repo"], r["pr"], r["from"], r["to"]) for r in rev})}


def main_amendment():
    res = {"detection": detection(), "M2_precision": precision(), "prevalence": prevalence(), "pr_precision": pr_precision(), "old_sample_recheck": old_recheck()}
    res["verdict"] = {"M1": res["detection"]["M1"]["pass"], "M2": res["M2_precision"]["pass"],
                      "move_signal_valid": res["detection"]["M1"]["pass"] and res["M2_precision"]["pass"]}
    (HERE / f"results-m{TAG}.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res["verdict"], indent=2))


def main():
    if TAG:
        return main_amendment()
    res = {"detection": detection(), "M2_precision": precision(), "prevalence": prevalence(), "scores": group_scores(), "real_prs": real_prs(), "gcb_exploratory": gcb()}
    d, s = res["detection"], res["scores"]
    res["verdict"] = {
        "engine_check": s["engine_check"]["pass"],
        "move_signal_valid": d["M1"]["pass"] and res["M2_precision"]["pass"],
        "group_scoring_valid": s["M3"]["pass"] and s["M4"]["pass"],
        "H10_separated": s["M5"]["pass"],
    }
    (HERE / "results-m.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res["verdict"], indent=2))


if __name__ == "__main__":
    main()
