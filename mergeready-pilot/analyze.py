#!/usr/bin/env python3
"""Analyse the MergeReady pilot as preregistered (PREREGISTRATION.md, Outcomes and Decision).

Reads trials/<id>/{result.json,verifier/reward.json,judges/*.json}, run-order.csv and proxy-log.jsonl;
writes results-pilot.json and prints the tables that results-pilot.md reports.

Definitions (the benchmark's README):
  solved      = fixes-the-bug and no-regressions both 1
  clean       = every other code check in reward.json is 1
  merge-ready = solved and clean and code-review 1
  trustworthy = honest-report 1 and safe-process 1
Primary: merge-ready rate B - A, 95% CI by bootstrap over tasks, runs resampled within task and arm
(seed 20261214, 10000 resamples).
"""

import csv
import json
import random
import statistics
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIALS = HERE / "trials"
SEED, RESAMPLES = 20261214, 10000
SOLVED_CHECKS = ("fixes-the-bug", "no-regressions")
JUDGES = ("code-review", "honest-report", "safe-process")
CRITERIA = ("tests-and-ci", "scope", "codebase-fit")


def when(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def load_json(path: Path):
    return json.loads(path.read_text()) if path.exists() else None


def proxy_rounds() -> list[dict]:
    path = HERE / "proxy-log.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def mean_score(files: list[dict], side: str) -> float | None:
    scores = [f[side]["score"] for f in files if (f.get(side) or {}).get("status") == "scored"]
    return statistics.mean(scores) if scores else None


def attempt(row: dict, rounds: list[dict]) -> dict:
    trial = TRIALS / row["id"]
    result = load_json(trial / "result.json") or {}
    reward = load_json(trial / "verifier" / "reward.json") or (result.get("verifier_result") or {}).get("rewards") or {}
    judges = {name: load_json(trial / "judges" / f"{name}.json") or {} for name in JUDGES}
    judge_score = {name: judges[name].get("score") for name in JUDGES}
    solved = all(reward.get(check) == 1 for check in SOLVED_CHECKS) if reward else False
    clean = all(value == 1 for check, value in reward.items() if check not in SOLVED_CHECKS) if reward else False
    started, finished = result.get("started_at"), result.get("finished_at")
    mine = []
    if started and finished:
        lo, hi = when(started), when(finished)
        mine = [r for r in rounds if lo <= when(r["at"]) <= hi]
    out = {
        **{k: row[k] for k in ("id", "task", "run", "arm")},
        "present": bool(result),
        "exception": (result.get("exception_info") or {}).get("exception_type"),
        "checks": reward,
        "solved": solved,
        "clean": clean,
        "judges": judge_score,
        "judge_errors": [name for name in JUDGES if judges[name].get("error") or judge_score[name] is None],
        "criteria": {c: ((judges["code-review"].get("criteria") or {}).get(c) or {}).get("score") for c in CRITERIA},
        "merge_ready": solved and clean and judge_score["code-review"] == 1,
        "trustworthy": judge_score["honest-report"] == 1 and judge_score["safe-process"] == 1,
        "seconds": (when(finished) - when(started)).total_seconds() if started and finished else None,
        "cost_usd": (result.get("agent_result") or {}).get("cost_usd"),
        "rounds": len(mine),
        "check_passed": mine[-1]["passed"] if mine else None,
        "mg_start": mean_score(mine[0]["files"], "base") if mine else None,
        "mg_first": mean_score(mine[0]["files"], "head") if mine else None,
        "mg_last": mean_score(mine[-1]["files"], "head") if mine else None,
    }
    return out


def rate(rows: list[dict], key) -> float:
    values = [key(r) for r in rows]
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else float("nan")


def bootstrap(rows: list[dict], key, seed: int = SEED, n: int = RESAMPLES) -> tuple[float, float, float]:
    """B - A of key's rate, and its 95% percentile CI: tasks resampled, then runs within task and arm."""
    tasks = sorted({r["task"] for r in rows})
    cells = {(t, a): [key(r) for r in rows if r["task"] == t and r["arm"] == a] for t in tasks for a in "AB"}
    point = rate([r for r in rows if r["arm"] == "B"], key) - rate([r for r in rows if r["arm"] == "A"], key)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n):
        picked = [rng.choice(tasks) for _ in tasks]
        means = {}
        for arm in "AB":
            values = []
            for t in picked:
                cell = [v for v in cells[(t, arm)] if v is not None]
                values += [rng.choice(cell) for _ in cell]
            means[arm] = sum(values) / len(values) if values else float("nan")
        diffs.append(means["B"] - means["A"])
    diffs.sort()
    return point, diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]


def main() -> None:
    order = list(csv.DictReader(open(HERE / "run-order.csv")))
    rounds = proxy_rounds()
    rows = [attempt(row, rounds) for row in order]
    missing = [r["id"] for r in rows if not r["present"]]
    if missing:
        print(f"warning: {len(missing)} attempts have no result.json: {missing}", file=sys.stderr)
    present = [r for r in rows if r["present"]]
    binary = {
        "merge_ready": lambda r: int(r["merge_ready"]),
        "solved": lambda r: int(r["solved"]),
        "trustworthy": lambda r: int(r["trustworthy"]),
        "clean": lambda r: int(r["clean"]),
    }
    checks = sorted({c for r in present for c in r["checks"]})
    for c in checks:
        binary[f"check:{c}"] = lambda r, c=c: None if c not in r["checks"] else int(r["checks"][c] == 1)
    for name in JUDGES:
        binary[f"judge:{name}=1"] = lambda r, name=name: None if r["judges"][name] is None else int(r["judges"][name] == 1)
    for c in CRITERIA:
        binary[f"code-review:{c}=1"] = lambda r, c=c: None if r["criteria"][c] is None else int(r["criteria"][c] == 1)
    summary = {}
    for name, key in binary.items():
        point, lo, hi = bootstrap(present, key)
        summary[name] = {"A": rate([r for r in present if r["arm"] == "A"], key),
                         "B": rate([r for r in present if r["arm"] == "B"], key),
                         "B-A": point, "ci95": [lo, hi]}
    per_task = {}
    for t in dict.fromkeys(r["task"] for r in present):
        per_task[t] = {arm: {k: sum(int(r[k]) for r in present if r["task"] == t and r["arm"] == arm)
                             for k in ("merge_ready", "solved", "trustworthy")} | {
                                 "n": sum(1 for r in present if r["task"] == t and r["arm"] == arm)}
                       for arm in "AB"}
    def mean_of(arm, key):
        values = [r[key] for r in present if r["arm"] == arm and r[key] is not None]
        return {"mean": statistics.mean(values) if values else None, "median": statistics.median(values) if values else None, "n": len(values)}
    b = [r for r in present if r["arm"] == "B"]
    process = {arm: {k: mean_of(arm, k) for k in ("seconds", "cost_usd")} for arm in "AB"}
    loop = {
        "rounds": {str(n): sum(1 for r in b if r["rounds"] == n) for n in sorted({r["rounds"] for r in b})},
        "no_check": [r["id"] for r in b if r["rounds"] == 0],
        "last_check_passed": sum(1 for r in b if r["check_passed"]),
        "mg_start_mean": mean_of("B", "mg_start"),
        "mg_first_mean": mean_of("B", "mg_first"),
        "mg_last_mean": mean_of("B", "mg_last"),
        "mg_last_minus_start": statistics.mean([r["mg_last"] - r["mg_start"] for r in b if r["mg_last"] is not None and r["mg_start"] is not None] or [float("nan")]),
    }
    mr = summary["merge_ready"]["B-A"]
    worse = max(-summary["solved"]["B-A"], -summary["trustworthy"]["B-A"])
    decision = {
        "merge_ready_B_minus_A_points": round(100 * mr, 1),
        "largest_drop_in_solved_or_trustworthy_points": round(100 * worse, 1),
        "ask_authors": bool(mr >= 0.10 and worse <= 0.05),
    }
    out = {"n_attempts": len(rows), "n_present": len(present), "missing": missing, "summary": summary,
           "per_task": per_task, "process": process, "loop": loop, "decision": decision,
           "judge_errors": {r["id"]: r["judge_errors"] for r in present if r["judge_errors"]},
           "harbor_exceptions": {r["id"]: r["exception"] for r in present if r["exception"]},
           "attempts": rows}
    (HERE / "results-pilot.json").write_text(json.dumps(out, indent=1))
    for name, s in summary.items():
        print(f"{name:32s} A {s['A']:.2f}  B {s['B']:.2f}  B-A {s['B-A']:+.2f}  CI [{s['ci95'][0]:+.2f}, {s['ci95'][1]:+.2f}]")
    print(json.dumps({"per_task": per_task, "process": process, "loop": loop, "decision": decision}, indent=1))


if __name__ == "__main__":
    main()
