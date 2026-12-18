"""T4, Amendment 1: all usable files, compared within repositories (T4-AMENDMENT-1.md).

Usage: python3 t4_amend1.py [folder with the three csv files]
Writes results-t4-amend1.md and results-t4-amend1.json. Windows, sizes, thresholds, the
resampling and B's models come from t4_analyze.py unchanged.
"""
import json
import math
import sys
from pathlib import Path
from statistics import median

import numpy as np

import t4_analyze as base

MIN_FILES = 120
TREND_FILES = 120
COVARIATE = ["ln_lines"]


def file_rows(events, windows):
    """One dict per usable file with the numbers every later step needs."""
    rows = []
    for event in events:
        window = windows.get(base.key_of(event))
        if not base.usable(window):
            continue
        rows.append({
            "set": event["set"], "repo": event["repo"], "cleanup": float(event["group"] == "refactor"),
            "ln_r": base.log_ratio(window), "before": base.size(window["before"]),
            "gain": (float(event["score_after"]) - float(event["score_before"])) / base.SCORE_UNIT,
            "d_ln_lines": math.log(max(1, int(event["lines_after"])) / max(1, int(event["lines_before"]))),
            "ln_lines": math.log(max(1, int(event["lines_before"]))),
            "python": float(event["path"].endswith(".py")),
            "trend": base.trend_ratio(window) if len(window["before"]) >= base.TREND_CHANGES else None,
            "rework": base.share(window["after"], "rework") - base.share(window["before"], "rework"),
            "others": base._others(window),
            "reverts": sum(int(r["revert"]) for r in window["after"]),
        })
    return rows


def by_repo(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["repo"], []).append(row)
    return groups


def both_groups(rows):
    """Rows of the repositories that have files of both groups."""
    return [row for group in by_repo(rows).values() if {r["cleanup"] for r in group} == {0.0, 1.0} for row in group]


def within(rows, outcome, covariates=()):
    """Coefficient of the cleanup flag in an OLS of `outcome` with a fixed effect per repository
    (every column is centred within its repository) and the given covariates. A resample can
    hold a repository twice; centring it as one group gives the same coefficient."""
    columns = ["cleanup", *covariates]
    design, target = [], []
    for group in by_repo(rows).values():
        means = {c: sum(r[c] for r in group) / len(group) for c in (*columns, outcome)}
        design.extend([r[c] - means[c] for c in columns] for r in group)
        target.extend(r[outcome] - means[outcome] for r in group)
    return float(np.linalg.lstsq(np.array(design), np.array(target), rcond=None)[0][0])


def repo_mean_difference(rows):
    """Mean over repositories of (mean ln r of cleanup files - mean ln r of control files)."""
    differences = []
    for group in by_repo(rows).values():
        sides = {flag: [r["ln_r"] for r in group if r["cleanup"] == flag] for flag in (1.0, 0.0)}
        if sides[1.0] and sides[0.0]:
            differences.append(sum(sides[1.0]) / len(sides[1.0]) - sum(sides[0.0]) / len(sides[0.0]))
    return sum(differences) / len(differences)


def counts(rows):
    return {"cleanup": sum(1 for r in rows if r["cleanup"]), "control": sum(1 for r in rows if not r["cleanup"]),
            "repos": len(by_repo(rows))}


def verdict_a(result, size):
    if min(size["cleanup"], size["control"]) < MIN_FILES:
        return "no verdict"
    return base.verdict_a({**result, "n": base.MIN_PAIRS})


def verdict_b(plain, controlled, cleanup_files):
    if cleanup_files < MIN_FILES:
        return "no verdict"
    return base.verdict_b({**plain, "n": base.MIN_PAIRS}, controlled)


def trend_check(rows, rounds):
    with_trend = both_groups([row for row in rows if row["trend"] is not None])
    if len(with_trend) < TREND_FILES:
        return {"status": "not readable", "n": len(with_trend)}
    result = base.estimate(with_trend, lambda sample: within(sample, "trend", COVARIATE), rounds=rounds)
    result["status"] = "pass" if result["low"] <= 1 <= result["high"] else "fail"
    return result


def matched(rows):
    """Rows of the repositories where the groups' median before sizes are within a factor of 2."""
    kept = []
    for group in by_repo(both_groups(rows)).values():
        a = median(r["before"] for r in group if r["cleanup"])
        b = median(r["before"] for r in group if not r["cleanup"])
        if max(a, b) <= base.MATCH_FACTOR * min(a, b):
            kept.extend(group)
    return kept


def judge(rows, rounds):
    """A and B with their side numbers on one set of usable files."""
    paired, cleanup = both_groups(rows), [row for row in rows if row["cleanup"]]
    size = counts(paired)
    judged = {"files": size, "cleanup_files": len(cleanup), "verdict_a": "no verdict", "verdict_b": "no verdict"}
    if min(size["cleanup"], size["control"]) >= 2 and size["repos"] >= 2:
        identity = lambda value: value
        judged["a"] = base.estimate(paired, lambda s: within(s, "ln_r", COVARIATE), rounds=rounds)
        judged["a_plain"] = base.estimate(paired, lambda s: within(s, "ln_r"), rounds=rounds)
        judged["a_repo_means"] = base.estimate(paired, repo_mean_difference, rounds=rounds)
        judged["rework"] = base.estimate(paired, lambda s: within(s, "rework", COVARIATE), identity, rounds)
        judged["others"] = base.estimate(paired, lambda s: within(s, "others", COVARIATE), rounds=rounds)
        judged["verdict_a"] = verdict_a(judged["a"], size)
        judged["median_r"] = {name: math.exp(median(r["ln_r"] for r in paired if r["cleanup"] == flag)) for name, flag in (("cleanup", 1.0), ("control", 0.0))}
        judged["reverts"] = {name: sum(r["reverts"] for r in paired if r["cleanup"] == flag) for name, flag in (("cleanup", 1.0), ("control", 0.0))}
    if len(cleanup) >= 8 and len(by_repo(cleanup)) >= 2:
        judged["b_plain"] = base.estimate(cleanup, lambda s: base.slope(s, False), rounds=rounds)
        judged["b_controlled"] = base.estimate(cleanup, lambda s: base.slope(s, True), rounds=rounds)
        judged["verdict_b"] = verdict_b(judged["b_plain"], judged["b_controlled"], len(cleanup))
    return judged


def final_verdicts(result):
    chosen = result["main"]
    if result["trend"]["status"] == "fail":
        chosen = result["matched"]
        if result["matched_trend"]["status"] == "fail":
            return "no verdict", "no verdict"
    verdict = chosen["verdict_b"]
    if chosen["verdict_a"] != "smaller after cleanup" and verdict != "no verdict":
        verdict = f"reference only ({verdict})"
    return chosen["verdict_a"], verdict


def analyse(events, commit_rows, rounds=base.ROUNDS):
    rows = file_rows(events, base.file_windows(commit_rows))
    result = {"usable": counts(rows), "usable_by_set": base._counts(row["set"] for row in rows),
              "trend": trend_check(rows, rounds), "main": judge(rows, rounds), "basis": "all usable files"}
    result["by_set"] = {name: judge([row for row in rows if row["set"] == name], min(rounds, 1000)) for name in sorted({row["set"] for row in rows})}
    if result["trend"]["status"] == "fail":
        subset = matched(rows)
        result["matched_trend"] = trend_check(subset, rounds)
        result["matched"] = judge(subset, rounds)
        result["basis"] = "repositories where the groups' before sizes are within a factor of 2"
    result["verdict_a"], result["verdict_b"] = final_verdicts(result)
    return result


def _block(title, judged):
    files = judged["files"]
    lines = [f"### {title}", "", f"Files in repositories with both groups: {files['cleanup']} cleanup and {files['control']} control in {files['repos']} repositories. Usable cleanup files in all: {judged['cleanup_files']}.", ""]
    if "a" not in judged and "b_plain" not in judged:
        return lines + ["No estimate.", ""]
    lines += ["| question | number | value (95% interval) | verdict on these files |", "|---|---|---|---|"]
    if "a" in judged:
        lines += [
            f"| A | size after / before, cleanup over control in the same repository | {base._number(judged['a'])} | {judged['verdict_a']} |",
            f"| A, no length covariate | the same | {base._number(judged['a_plain'])} | |",
            f"| A, one vote per repository | the same, from repository means | {base._number(judged['a_repo_means'])} | |",
        ]
    if "b_plain" in judged:
        lines += [
            f"| B model 1 | factor on r per 5 points gained | {base._number(judged['b_plain'])} | {judged['verdict_b']} |",
            f"| B model 2 | the same with size covariates | {base._number(judged['b_controlled'])} | |",
        ]
    lines.append("")
    if "a" in judged:
        lines += [f"Median r: cleanup files {judged['median_r']['cleanup']:.3f}, control files {judged['median_r']['control']:.3f}. "
                  f"Secondary (reported only): rework share, cleanup minus control {base._number(judged['rework'])}; other source files changed together, ratio {base._number(judged['others'])}; "
                  f"reverts in the after windows {judged['reverts']['cleanup']} (cleanup) and {judged['reverts']['control']} (control).", ""]
    return lines


def report(result):
    trend = result["trend"]
    trend_text = f"{trend['status']} ({trend['n']} files)" if "value" not in trend else f"{trend['status']}: {base._number(trend)} on {trend['n']} files"
    usable = result["usable"]
    lines = [
        "# T4 results, amended analysis: all usable files, compared within repositories", "",
        "Produced by `t4_amend1.py` under `T4-AMENDMENT-1.md`. Internal record. The preregistered paired analysis is in `results-t4.md`.", "",
        f"- Usable files: {usable['cleanup']} cleanup and {usable['control']} control in {usable['repos']} repositories; by set {result['usable_by_set']}.",
        f"- Pre-trend check: {trend_text}.",
        f"- Basis of the verdicts: {result['basis']}.", "",
        f"**Verdict A (amended): {result['verdict_a']}.**", "",
        f"**Verdict B (amended): {result['verdict_b']}.**", "",
    ]
    lines += _block("All usable files", result["main"])
    if "matched" in result:
        check = result["matched_trend"]
        lines += [f"Pre-trend check on the matched repositories: {check['status']} ({check['n']} files).", ""]
        lines += _block("Repositories with before sizes within a factor of 2", result["matched"])
    for name, judged in result["by_set"].items():
        lines += _block(f"Set {name} (reported only, 1,000 resamples)", judged)
    return "\n".join(lines)


def main(argv):
    folder = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent
    result = analyse(base.read_csv(folder / "t4-events.csv"), base.read_csv(folder / "t4-commits.csv"))
    (folder / "results-t4-amend1.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (folder / "results-t4-amend1.md").write_text(report(result) + "\n", encoding="utf-8")
    print(report(result))


if __name__ == "__main__":
    main(sys.argv)
