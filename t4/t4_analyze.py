"""T4 analysis, fixed before the history was read. Writes results-t4.md and results-t4.json.

Rules: PREREGISTRATION-T4.md. Usage: python3 t4_analyze.py [folder with the three csv files]
"""
import csv
import json
import math
import random
import sys
from pathlib import Path
from statistics import median

import numpy as np

SEED = 20261218
ROUNDS = 5000
MIN_CHANGES = 3          # a file needs this many changes in each window
MIN_PAIRS = 120
TREND_CHANGES = 4        # changes in the before window needed for the pre-trend check
TREND_PAIRS = 60
MATCH_FACTOR = 2.0       # fallback: before sizes of the two files within this factor
SMALLER, FLAT_LOW, FLAT_HIGH = 0.90, 0.90, 1.10
FLAT_BOUNDS = (0.85, 1.18)
SLOPE = 0.95             # factor on r for each 5 points gained
SCORE_UNIT = 5.0


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def key_of(row):
    return row["set"], row["pair"], row["group"]


def file_windows(commit_rows):
    """{file key: {"before": [...], "after": [...]}} with the window rows nearest first."""
    windows = {}
    for row in sorted(commit_rows, key=lambda r: int(r["order"])):
        windows.setdefault(key_of(row), {"before": [], "after": []})[row["window"]].append(row)
    return windows


def size(rows):
    return median(float(row["lines"]) for row in rows)


def usable(window):
    return window is not None and len(window["before"]) >= MIN_CHANGES and len(window["after"]) >= MIN_CHANGES


def log_ratio(window):
    return math.log(size(window["after"]) / size(window["before"]))


def halves(rows):
    """The older and the newer half of a before window (nearest first); a middle change is dropped."""
    half = len(rows) // 2
    return rows[len(rows) - half:], rows[:half]


def trend_ratio(window):
    older, newer = halves(window["before"])
    return math.log(size(newer) / size(older))


def share(rows, column):
    return sum(int(row[column]) for row in rows) / len(rows)


def pair_rows(events, windows):
    """One dict per usable pair with the numbers every later step needs."""
    by_pair = {}
    for event in events:
        by_pair.setdefault((event["set"], event["pair"]), {})[event["group"]] = event
    rows = []
    for (name, pair), both in sorted(by_pair.items()):
        refactor, control = both.get("refactor"), both.get("control")
        if refactor is None or control is None:
            continue
        treated, base = windows.get(key_of(refactor)), windows.get(key_of(control))
        if not (usable(treated) and usable(base)):
            continue
        row = {
            "set": name, "pair": pair, "repo": refactor["repo"],
            "ln_r": log_ratio(treated), "ln_r_control": log_ratio(base),
            "before": size(treated["before"]), "before_control": size(base["before"]),
            "gain": (float(refactor["score_after"]) - float(refactor["score_before"])) / SCORE_UNIT,
            "d_ln_lines": math.log(max(1, int(refactor["lines_after"])) / max(1, int(refactor["lines_before"]))),
            "ln_lines": math.log(max(1, int(refactor["lines_before"]))),
            "python": float(refactor["path"].endswith(".py")),
            "trend": None,
            "rework": (share(treated["after"], "rework") - share(treated["before"], "rework"))
                      - (share(base["after"], "rework") - share(base["before"], "rework")),
            "others": _others(treated) - _others(base),
            "reverts": sum(int(r["revert"]) for r in treated["after"]),
            "reverts_control": sum(int(r["revert"]) for r in base["after"]),
        }
        row["d"] = row["ln_r"] - row["ln_r_control"]
        if len(treated["before"]) >= TREND_CHANGES and len(base["before"]) >= TREND_CHANGES:
            row["trend"] = trend_ratio(treated) - trend_ratio(base)
        rows.append(row)
    return rows


def _others(window):
    after = median(int(row["other_sources"]) for row in window["after"])
    before = median(int(row["other_sources"]) for row in window["before"])
    return math.log1p(after) - math.log1p(before)


def mean_of(rows, column):
    return sum(row[column] for row in rows) / len(rows)


def slope(rows, controlled):
    """Coefficient of the score gain in an OLS of ln r; `controlled` adds the size covariates."""
    columns = ["gain"] + (["d_ln_lines", "ln_lines", "python"] if controlled else [])
    design = np.array([[1.0] + [row[c] for c in columns] for row in rows])
    target = np.array([row["ln_r"] for row in rows])
    return float(np.linalg.lstsq(design, target, rcond=None)[0][1])


def interval(rows, statistic, rounds=ROUNDS, seed=SEED):
    """Percentile interval of `statistic` over resampled repositories."""
    by_repo = {}
    for row in rows:
        by_repo.setdefault(row["repo"], []).append(row)
    repos = sorted(by_repo)
    rng = random.Random(seed)
    values = []
    for _ in range(rounds):
        sample = [row for repo in rng.choices(repos, k=len(repos)) for row in by_repo[repo]]
        values.append(statistic(sample))
    values.sort()
    return values[int(0.025 * rounds)], values[int(0.975 * rounds) - 1]


def estimate(rows, statistic, transform=math.exp, rounds=ROUNDS):
    low, high = interval(rows, statistic, rounds)
    return {"value": transform(statistic(rows)), "low": transform(low), "high": transform(high), "n": len(rows)}


def verdict_a(result):
    if result["n"] < MIN_PAIRS:
        return "no verdict"
    if result["value"] <= SMALLER and result["high"] < 1:
        return "smaller after cleanup"
    inside = FLAT_BOUNDS[0] <= result["low"] and result["high"] <= FLAT_BOUNDS[1]
    if FLAT_LOW <= result["value"] <= FLAT_HIGH and inside:
        return "no difference"
    return "not shown"


def holds(result):
    return result["value"] <= SLOPE and result["high"] < 1


def verdict_b(plain, controlled):
    if plain["n"] < MIN_PAIRS:
        return "no verdict"
    if holds(plain) and holds(controlled):
        return "score gain goes with lower cost, beyond size"
    if holds(plain):
        return "explained by size"
    return "not shown"


def trend_check(rows, rounds=ROUNDS):
    with_trend = [row for row in rows if row["trend"] is not None]
    if len(with_trend) < TREND_PAIRS:
        return {"status": "not readable", "n": len(with_trend)}
    result = estimate(with_trend, lambda sample: mean_of(sample, "trend"), rounds=rounds)
    result["status"] = "pass" if result["low"] <= 1 <= result["high"] else "fail"
    return result


def matched(rows):
    return [row for row in rows
            if max(row["before"], row["before_control"]) <= MATCH_FACTOR * min(row["before"], row["before_control"])]


def judge(rows, rounds=ROUNDS):
    """A, B and the secondary numbers on one set of pairs."""
    if len(rows) < 2:
        return {"n": len(rows), "verdict_a": "no verdict", "verdict_b": "no verdict"}
    a = estimate(rows, lambda sample: mean_of(sample, "d"), rounds=rounds)
    plain = estimate(rows, lambda sample: slope(sample, False), rounds=rounds)
    controlled = estimate(rows, lambda sample: slope(sample, True), rounds=rounds)
    identity = lambda value: value
    return {
        "n": len(rows), "repos": len({row["repo"] for row in rows}),
        "a": a, "verdict_a": verdict_a(a),
        "b_plain": plain, "b_controlled": controlled, "verdict_b": verdict_b(plain, controlled),
        "rework": estimate(rows, lambda sample: mean_of(sample, "rework"), identity, rounds),
        "others": estimate(rows, lambda sample: mean_of(sample, "others"), rounds=rounds),
        "reverts": sum(row["reverts"] for row in rows),
        "reverts_control": sum(row["reverts_control"] for row in rows),
        "median_r": math.exp(median(row["ln_r"] for row in rows)),
        "median_r_control": math.exp(median(row["ln_r_control"] for row in rows)),
    }


def analyse(events, commit_rows, file_rows, rounds=ROUNDS):
    rows = pair_rows(events, file_windows(commit_rows))
    trend = trend_check(rows, rounds)
    result = {
        "events": len(events),
        "files_ok": sum(1 for row in file_rows if row["status"] == "ok"),
        "files_by_status": _counts(row["status"] for row in file_rows),
        "pairs": len({(e["set"], e["pair"]) for e in events}),
        "usable_by_set": _counts(row["set"] for row in rows),
        "trend": trend, "main": judge(rows, rounds), "basis": "all usable pairs",
    }
    if trend["status"] == "fail":
        subset = matched(rows)
        result["matched_trend"] = trend_check(subset, rounds)
        result["matched"] = judge(subset, rounds)
        result["basis"] = "pairs with before sizes within a factor of 2"
    result["verdict_a"], result["verdict_b"] = final_verdicts(result)
    return result


def final_verdicts(result):
    chosen = result["main"]
    if result["trend"]["status"] == "fail":
        chosen = result["matched"]
        if result["matched_trend"]["status"] == "fail" or chosen["n"] < MIN_PAIRS:
            return "no verdict", "no verdict"
    verdict = chosen["verdict_b"]
    if chosen["verdict_a"] != "smaller after cleanup" and verdict != "no verdict":
        verdict = f"reference only ({verdict})"
    return chosen["verdict_a"], verdict


def _counts(values):
    counts = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def _number(result, digits=3):
    return f"{result['value']:.{digits}f} ({result['low']:.{digits}f} to {result['high']:.{digits}f})"


def _block(title, judged):
    if "a" not in judged:
        return [f"### {title}", "", f"Usable pairs: {judged['n']}. No estimate.", ""]
    return [
        f"### {title}", "",
        f"Usable pairs: {judged['n']} in {judged['repos']} repositories.", "",
        "| question | number | value (95% interval) | verdict on these pairs |", "|---|---|---|---|",
        f"| A | size after / before, cleanup over control | {_number(judged['a'])} | {judged['verdict_a']} |",
        f"| B model 1 | factor on r per 5 points gained | {_number(judged['b_plain'])} | {judged['verdict_b']} |",
        f"| B model 2 | the same with size covariates | {_number(judged['b_controlled'])} | |", "",
        f"Median r: cleanup files {judged['median_r']:.3f}, control files {judged['median_r_control']:.3f}.", "",
        "Secondary (reported only): rework share, difference in differences "
        f"{_number(judged['rework'])}; other source files changed together, ratio {_number(judged['others'])}; "
        f"reverts in the after windows {judged['reverts']} (cleanup) and {judged['reverts_control']} (control).", "",
    ]


def report(result):
    trend = result["trend"]
    trend_text = f"{trend['status']} ({trend['n']} pairs)" if "value" not in trend else \
        f"{trend['status']}: {_number(trend)} on {trend['n']} pairs"
    lines = [
        "# T4 results: the cost of the next change, from history", "",
        "Produced by `t4_analyze.py` as preregistered (`PREREGISTRATION-T4.md`). Internal record.", "",
        f"- Event files: {result['events']} ({result['pairs']} pairs). Collection status: {result['files_by_status']}.",
        f"- Usable pairs by set: {result['usable_by_set']}.",
        f"- Pre-trend check: {trend_text}.",
        f"- Basis of the verdicts: {result['basis']}.", "",
        f"**Verdict A: {result['verdict_a']}.**", "",
        f"**Verdict B: {result['verdict_b']}.**", "",
    ]
    lines += _block("All usable pairs", result["main"])
    if "matched" in result:
        check = result["matched_trend"]
        lines += [f"Pre-trend check on the matched pairs: {check['status']} ({check['n']} pairs).", ""]
        lines += _block("Pairs with before sizes within a factor of 2", result["matched"])
    return "\n".join(lines)


def main(argv):
    folder = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent
    result = analyse(read_csv(folder / "t4-events.csv"), read_csv(folder / "t4-commits.csv"),
                     read_csv(folder / "t4-files.csv"))
    (folder / "results-t4.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (folder / "results-t4.md").write_text(report(result) + "\n", encoding="utf-8")
    print(report(result))


if __name__ == "__main__":
    main(sys.argv)
