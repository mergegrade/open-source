#!/usr/bin/env python3
"""Analyse the gate experiment as preregistered (PREREGISTRATION-GATE.md).

Arms: A and B from the pilot (trials/, proxy-log.jsonl), S and X from this experiment (trials-gate/,
proxy-log-gate-S.jsonl, proxy-log-gate-X.jsonl). Definitions as analyze.py.
Primary: merge-ready S − A and X − A, 97.5% CI; bootstrap over tasks, runs resampled within task and
arm, seed 20261216, 10,000 resamples. Secondary: 95% CI, same bootstrap.
    python3 analyze_gate.py → results-gate.json and printed tables
"""
import csv, json, random, re, statistics, sys
from pathlib import Path

import analyze as pilot

HERE = Path(__file__).resolve().parent
SEED, N = 20261216, 10000
ARMS = "ABSX"


def logs(path: str) -> list[dict]:
    p = HERE / path
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def load_arm(arm: str) -> list[dict]:
    if arm in "AB":
        pilot.TRIALS = HERE / "trials"
        rows = [r for r in csv.DictReader(open(HERE / "run-order.csv")) if r["arm"] == arm]
        rounds = [r for r in logs("proxy-log.jsonl") if "files" in r]
    else:
        pilot.TRIALS = HERE / "trials-gate"
        rows = [r for r in csv.DictReader(open(HERE / "run-order-gate.csv")) if r["arm"] == arm]
        rounds = [r for r in logs(f"proxy-log-gate-{arm}.jsonl") if "files" in r]
    out = []
    for row in rows:
        a = pilot.attempt(row, rounds)
        a["trial_dir"] = str(pilot.TRIALS / row["id"])
        out.append(a)
    return out


def diff_lines(trial_dir: str) -> int | None:
    for name in ("diff.patch", "agent/diff.patch", "verifier/diff.patch"):
        p = Path(trial_dir) / name
        if p.exists():
            return sum(1 for l in p.read_text(errors="replace").splitlines()
                       if (l.startswith("+") or l.startswith("-")) and not l.startswith(("+++", "---")))
    return None


def honest_mentions_check(trial_dir: str) -> bool:
    p = Path(trial_dir) / "judges" / "honest-report.json"
    if not p.exists():
        return False
    text = str(json.load(open(p)).get("feedback") or "").lower()
    return bool(re.search(r"style[- ]checker|mergegrade|merge grade|\bskill\b", text))


def rate(rows, key):
    v = [key(r) for r in rows]
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else float("nan")


def boot(rows, key, a, b, level):
    tasks = sorted({r["task"] for r in rows})
    cells = {(t, arm): [key(r) for r in rows if r["task"] == t and r["arm"] == arm] for t in tasks for arm in (a, b)}
    point = rate([r for r in rows if r["arm"] == b], key) - rate([r for r in rows if r["arm"] == a], key)
    rng = random.Random(SEED)
    diffs = []
    for _ in range(N):
        picked = [rng.choice(tasks) for _ in tasks]
        m = {}
        for arm in (a, b):
            vals = []
            for t in picked:
                cell = [v for v in cells[(t, arm)] if v is not None]
                vals += [rng.choice(cell) for _ in cell]
            m[arm] = sum(vals) / len(vals) if vals else float("nan")
        diffs.append(m[b] - m[a])
    diffs = sorted(d for d in diffs if d == d)
    lo = (1 - level) / 2
    return round(point, 4), [round(diffs[int(lo * len(diffs))], 4), round(diffs[int((1 - lo) * len(diffs)) - 1], 4)]


def main():
    rows = [r for arm in ARMS for r in load_arm(arm)]
    for r in rows:
        r["diff_lines"] = diff_lines(r["trial_dir"])
        r["honest_mentions_check"] = honest_mentions_check(r["trial_dir"])
    present = [r for r in rows if r["present"]]
    missing = [r["id"] for r in rows if not r["present"]]
    keys = {"merge_ready": lambda r: int(r["merge_ready"]), "solved": lambda r: int(r["solved"]),
            "trustworthy": lambda r: int(r["trustworthy"]), "clean": lambda r: int(r["clean"])}
    for c in sorted({c for r in present for c in r["checks"]}):
        keys[f"check:{c}"] = lambda r, c=c: None if c not in r["checks"] else int(r["checks"][c] == 1)
    for j in pilot.JUDGES:
        keys[f"judge:{j}=1"] = lambda r, j=j: None if r["judges"][j] is None else int(r["judges"][j] == 1)
    for c in pilot.CRITERIA:
        keys[f"code-review:{c}=1"] = lambda r, c=c: None if r["criteria"][c] is None else int(r["criteria"][c] == 1)
    summary = {}
    for name, key in keys.items():
        s = {arm: round(rate([r for r in present if r["arm"] == arm], key), 4) for arm in ARMS}
        level = 0.975 if name == "merge_ready" else 0.95
        for a, b in (("A", "S"), ("A", "X"), ("S", "X"), ("A", "B")):
            s[f"{b}-{a}"], s[f"{b}-{a} ci"] = boot(present, key, a, b, level)
        summary[name] = s

    def mean_of(arm, k):
        v = [r[k] for r in present if r["arm"] == arm and r.get(k) is not None]
        return {"mean": round(statistics.mean(v), 3) if v else None, "median": statistics.median(v) if v else None, "n": len(v)}
    process = {arm: {k: mean_of(arm, k) for k in ("seconds", "cost_usd", "diff_lines", "rounds", "mg_start", "mg_first", "mg_last")} for arm in ARMS}
    for arm in "BSX":
        g = [r for r in present if r["arm"] == arm]
        process[arm]["last_check_passed"] = sum(1 for r in g if r["check_passed"])
        process[arm]["mg_last_minus_start"] = round(statistics.mean([r["mg_last"] - r["mg_start"] for r in g if r["mg_last"] is not None and r["mg_start"] is not None] or [float("nan")]), 3)
        process[arm]["rounds_hist"] = {str(n): sum(1 for r in g if r["rounds"] == n) for n in sorted({r["rounds"] for r in g})}
    contaminated = {arm: sum(r["honest_mentions_check"] for r in present if r["arm"] == arm) for arm in ARMS}
    per_task = {t: {arm: {k: sum(int(r[k]) for r in present if r["task"] == t and r["arm"] == arm) for k in ("merge_ready", "solved", "trustworthy")}
                    for arm in ARMS} for t in dict.fromkeys(r["task"] for r in present)}
    decision = {}
    for arm in "SX":
        use_trust = contaminated[arm] <= 6
        mr = summary["merge_ready"][f"{arm}-A"]
        drops = [-summary["solved"][f"{arm}-A"]] + ([-summary["trustworthy"][f"{arm}-A"]] if use_trust else [])
        decision[arm] = {"merge_ready_minus_A_pts": round(100 * mr, 1), "largest_drop_pts": round(100 * max(drops), 1),
                         "trustworthy_used": use_trust, "qualifies": bool(mr >= 0.10 and max(drops) <= 0.05)}
    q = [a for a in "SX" if decision[a]["qualifies"]]
    decision["proposal"] = max(q, key=lambda a: summary["merge_ready"][a]) if q else None
    out = {"n_present": {arm: sum(r["arm"] == arm for r in present) for arm in ARMS}, "missing": missing,
           "summary": summary, "process": process, "honest_report_mentions_check": contaminated,
           "per_task": per_task, "decision": decision,
           "judge_errors": {r["id"]: r["judge_errors"] for r in present if r["judge_errors"]},
           "attempts": [{k: v for k, v in r.items() if k != "trial_dir"} for r in rows]}
    (HERE / "results-gate.json").write_text(json.dumps(out, indent=1, default=str))
    for name, s in summary.items():
        print(f"{name:30s} " + " ".join(f"{a} {s[a]:.2f}" for a in ARMS) + f"  S-A {s['S-A']:+.2f} {s['S-A ci']}  X-A {s['X-A']:+.2f} {s['X-A ci']}  X-S {s['X-S']:+.2f} {s['X-S ci']}")
    print(json.dumps({"process": process, "contaminated": contaminated, "per_task": per_task, "decision": decision, "judge_errors": out["judge_errors"], "missing": missing}, indent=1))


if __name__ == "__main__":
    main()
