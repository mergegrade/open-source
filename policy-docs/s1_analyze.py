"""S1, analysis (PREREGISTRATION-S1.md): is the next change cheaper or better on cleaned code?

Reads s1-tasks.csv, s1-runs.csv, s1-pair-items.csv, s1-pair-<labeller>.csv, s1-pair-calls-<labeller>.csv
and s1-complexity.csv. Writes results-s1.md and results-s1.json.
"""
import csv
import json
import math
import random
from collections import Counter
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
SEED = 20261222
ROUNDS = 2000
CHEAPER = 0.85       # geometric mean of cost with a cleanup over cost without
WIN = 0.60
VALID_MARGIN = 0.05
NEED_COST_PAIRS = 20
NEED_READ, NEED_DECIDED, NEED_OUTSIDE = 20, 15, 10
LABELLERS = ("claude", "aside", "codex")
OUTSIDE = "codex"
ARMS = {"C": "the files the task changes cleaned first", "E": "their neighbours cleaned first"}
RAN = ("ok", "timeout")
NUMBERS = ("turns", "output_tokens", "seconds", "failed_test_runs")


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def valid(run):
    """The task run finished with its tests passing and no failed type check."""
    return run is not None and run["status"] == "ok" and run["tests_ok"] == "1" and run["typecheck_ok"] != "0"


def percentile_interval(draws):
    draws = sorted(draws)
    return (draws[int(0.025 * len(draws))], draws[min(len(draws) - 1, int(0.975 * len(draws)))]) if draws else (None, None)


def resampled(rows, statistic, seed=SEED, rounds=ROUNDS):
    """Percentile interval of `statistic` over resamples of `rows`; draws that give None are left out."""
    rnd = random.Random(seed)
    draws = [statistic([rnd.choice(rows) for _ in rows]) for _ in range(rounds)] if rows else []
    return percentile_interval([value for value in draws if value is not None])


def leave_one_out(rows, statistic):
    values = [statistic([row for row in rows if row["repo"] != repo]) for repo in sorted({row["repo"] for row in rows})]
    values = [value for value in values if value is not None]
    return (min(values), max(values)) if values else (None, None)


# --- validity and cost ---------------------------------------------------------------------------

def validity(runs, arm, tasks):
    """Valid share of each side over the tasks where both task runs ran."""
    both = [task for task in tasks if all(runs.get((task, a), {}).get("status") in RAN for a in (arm, "N"))]
    rate = lambda a: sum(valid(runs[(task, a)]) for task in both) / len(both) if both else None
    return {"tasks": len(both), "arm": rate(arm), "none": rate("N")}


def cost_pairs(runs, arm, repo_of):
    """One row per task whose two task runs are valid and priced: the log of cost with over cost without."""
    pairs = []
    for task, repo in repo_of.items():
        with_cleanup, without = runs.get((task, arm)), runs.get((task, "N"))
        costs = [number(run["cost_usd"]) if valid(run) else None for run in (with_cleanup, without)]
        if all(cost is not None and cost > 0 for cost in costs):
            pairs.append({"task": task, "repo": repo, "log_ratio": math.log(costs[0] / costs[1])})
    return pairs


def geometric_mean(pairs):
    return math.exp(sum(pair["log_ratio"] for pair in pairs) / len(pairs)) if pairs else None


def cost_verdict(pairs, rates):
    if len(pairs) < NEED_COST_PAIRS:
        return "none (too few valid pairs)"
    ratio, (low, high), loo = geometric_mean(pairs), resampled(pairs, geometric_mean), leave_one_out(pairs, geometric_mean)
    if ratio <= CHEAPER and high < 1 and loo[1] < 1:
        return "next change cheaper" if rates["arm"] >= rates["none"] - VALID_MARGIN else "next change cheaper, validity lower"
    if ratio >= 1 / CHEAPER and low > 1 and loo[0] > 1:
        return "next change more expensive"
    return "not shown"


def cost_result(runs, arm, repo_of):
    pairs, rates = cost_pairs(runs, arm, repo_of), validity(runs, arm, list(repo_of))
    low, high = resampled(pairs, geometric_mean)
    loo = leave_one_out(pairs, geometric_mean)
    return {"pairs": len(pairs), "ratio": geometric_mean(pairs), "low": low, "high": high, "leave_one_out_low": loo[0], "leave_one_out_high": loo[1],
            "validity": rates, "verdict": cost_verdict(pairs, rates)}


# --- the pair reading ----------------------------------------------------------------------------

def majority(answers):
    """An arm or "same" that two or more labellers gave, else "split"."""
    top, count = Counter(answers).most_common(1)[0] if answers else ("split", 0)
    return top if count >= 2 else "split"


def pair_rows(items, read, comparison, repo_of):
    """One row per pair that two or more labellers read: the majority and the outside labeller's answer."""
    rows = []
    for item in items:
        given = [read[labeller][item["item"]] for labeller in LABELLERS if item["item"] in read[labeller]]
        if item["comparison"] == comparison and len(given) >= 2:
            rows.append({"task": item["task"], "repo": repo_of[item["task"]], "outcome": majority(given), "outside": read[OUTSIDE].get(item["item"])})
    return rows


def share_of(arm, key="outcome"):
    def statistic(rows):
        counts = Counter(row[key] for row in rows)
        return counts[arm] / (counts[arm] + counts["N"]) if counts[arm] + counts["N"] else None
    return statistic


def reading_verdict(rows, arm, rates):
    counts = Counter(row["outcome"] for row in rows)
    decided = counts[arm] + counts["N"]
    if len(rows) < NEED_READ:
        return "none (too few pairs read)"
    if counts["same"] >= len(rows) / 2:
        return "no practical difference"
    if decided < NEED_DECIDED:
        return "none (too few decided pairs)"
    value, (low, high), loo = share_of(arm)(rows), resampled(rows, share_of(arm)), leave_one_out(rows, share_of(arm))
    outside_counts = Counter(row["outside"] for row in rows)
    outside = share_of(arm, "outside")(rows) if outside_counts[arm] + outside_counts["N"] >= NEED_OUTSIDE else None
    if value >= WIN and low > 0.5 and loo[0] > 0.5 and outside is not None and outside > 0.5:
        return f"{arm} better" if rates["arm"] >= rates["none"] - VALID_MARGIN else f"{arm} better at a cost"
    if value <= 1 - WIN and high < 0.5 and loo[1] < 0.5 and outside is not None and outside < 0.5:
        return "N better"
    return "not shown"


def reading_result(items, read, arm, repo_of, rates):
    rows = pair_rows(items, read, f"{arm}N", repo_of)
    counts = Counter(row["outcome"] for row in rows)
    low, high = resampled(rows, share_of(arm))
    loo = leave_one_out(rows, share_of(arm))
    by_labeller = {labeller: dict(Counter(read[labeller][item["item"]] for item in items
                                          if item["comparison"] == f"{arm}N" and item["item"] in read[labeller])) for labeller in LABELLERS}
    return {"read": len(rows), "arm": counts[arm], "none": counts["N"], "same": counts["same"], "split": counts["split"],
            "share": share_of(arm)(rows), "low": low, "high": high, "leave_one_out_low": loo[0], "leave_one_out_high": loo[1],
            "outside_share": share_of(arm, "outside")(rows), "by_labeller": by_labeller, "verdict": reading_verdict(rows, arm, rates)}


# --- secondary numbers ---------------------------------------------------------------------------

def medians(runs, arm, tasks):
    """Medians over the tasks whose two task runs are valid, for the arm and for N."""
    both = [task for task in tasks if valid(runs.get((task, arm))) and valid(runs.get((task, "N")))]
    out = {"tasks": len(both)}
    for name in (*NUMBERS, "changed_lines", "total_cost"):
        for side, key in (("arm", arm), ("none", "N")):
            values = [measure(runs[(task, key)], name) for task in both]
            values = [value for value in values if value is not None]
            out[f"{name}_{side}"] = median(values) if values else None
    return out


def measure(run, name):
    if name == "changed_lines":
        added, deleted = number(run["added_lines"]), number(run["deleted_lines"])
        return None if added is None or deleted is None else added + deleted
    if name == "total_cost":
        cost = number(run["cost_usd"])
        return None if cost is None else cost + (number(run.get("cleanup_cost_usd")) or 0.0)
    return number(run.get(name))


def cleanups(runs, arm):
    """What happened to the arm's cleanups: counts by the row's status, and the medians of those that ran."""
    mine = [run for (_, a), run in runs.items() if a == arm]
    ran = [run for run in mine if run["status"] in RAN]
    lines = [number(run["cleanup_added"]) + number(run["cleanup_deleted"]) for run in ran if number(run["cleanup_added"]) is not None and number(run["cleanup_deleted"]) is not None]
    gain = [number(run["cleanup_score_after"]) - number(run["cleanup_score_start"]) for run in ran
            if number(run["cleanup_score_after"]) is not None and number(run["cleanup_score_start"]) is not None]
    return {"status": dict(Counter(run["status"] for run in mine)), "median_lines": median(lines) if lines else None,
            "mean_score_gain": sum(gain) / len(gain) if gain else None,
            "cost_usd": round(sum(number(run.get("cleanup_cost_usd")) or 0.0 for run in mine), 2)}


def complexity_change(rows):
    """{(task, arm): mean cognitive complexity per function of the task-changed files, end minus start}."""
    sums = {}
    for row in rows:
        if row["status"] == "ok":
            entry = sums.setdefault((row["task"], row["arm"]), {"start": [0, 0], "end": [0, 0]})[row["side"]]
            entry[0] += int(row["cc_sum"])
            entry[1] += int(row["functions"])
    per_function = lambda pair: pair[0] / pair[1] if pair[1] else 0.0
    return {key: per_function(value["end"]) - per_function(value["start"]) for key, value in sums.items()}


def complexity_result(change, runs, arm, tasks):
    """Mean of (change with the cleanup) minus (change without), over tasks with both valid."""
    pairs = [{"d": change[(task, arm)] - change[(task, "N")]} for task in tasks
             if (task, arm) in change and (task, "N") in change and valid(runs.get((task, arm))) and valid(runs.get((task, "N")))]
    mean = lambda rows: sum(row["d"] for row in rows) / len(rows) if rows else None
    low, high = resampled(pairs, mean)
    return {"tasks": len(pairs), "difference": mean(pairs), "low": low, "high": high}


def labelling(labeller):
    calls = read_csv(f"s1-pair-calls-{labeller}.csv")
    return {"calls": len(calls), "failed": sum(call["status"] != "ok" for call in calls), "models": sorted({call["model"] for call in calls}),
            "minutes": round(sum(float(call["seconds"]) for call in calls) / 60, 1), "cost_usd": round(sum(float(call["cost_usd"] or 0) for call in calls), 2)}


# --- the whole analysis --------------------------------------------------------------------------

def analyze():
    repo_of = {task["task"]: task["repo"] for task in read_csv("s1-tasks.csv")}
    runs = {(run["task"], run["arm"]): run for run in read_csv("s1-runs.csv")}
    items = read_csv("s1-pair-items.csv")
    read = {labeller: {row["item"]: row["better"] for row in read_csv(f"s1-pair-{labeller}.csv") if row["status"] == "ok" and row["better"]}
            for labeller in LABELLERS}
    change = complexity_change(read_csv("s1-complexity.csv"))
    result = {"tasks": len(repo_of), "runs": dict(Counter(f"{run['arm']} {run['status']}" for run in runs.values())), "arms": {},
              "agent_cost_usd": round(sum((number(run["cost_usd"]) or 0) + (number(run.get("cleanup_cost_usd")) or 0) for run in runs.values()), 2),
              "labelling": {labeller: labelling(labeller) for labeller in LABELLERS}}
    for arm in ARMS:
        cost = cost_result(runs, arm, repo_of)
        result["arms"][arm] = {"cost": cost, "reading": reading_result(items, read, arm, repo_of, cost["validity"]),
                               "medians": medians(runs, arm, list(repo_of)), "cleanups": cleanups(runs, arm),
                               "complexity": complexity_result(change, runs, arm, list(repo_of))}
    return result


# --- the report ----------------------------------------------------------------------------------

def pct(value):
    return "n/a" if value is None else f"{100 * value:.1f}%"


def num(value, digits=2):
    return "n/a" if value is None else f"{value:.{digits}f}"


def arm_lines(arm, a):
    cost, reading, m, c, x = a["cost"], a["reading"], a["medians"], a["cleanups"], a["complexity"]
    v = cost["validity"]
    return [
        f"## {arm} against N: {ARMS[arm]}", "",
        f"**Cost of the next change: {cost['verdict']}.** {cost['pairs']} valid pairs; cost with the cleanup over cost without, geometric mean "
        f"{num(cost['ratio'])} ({num(cost['low'])} to {num(cost['high'])}); leaving one repository out {num(cost['leave_one_out_low'])} to {num(cost['leave_one_out_high'])}.", "",
        f"**The change itself, read blind: {reading['verdict']}.** {reading['read']} pairs: {arm} {reading['arm']}, N {reading['none']}, same {reading['same']}, "
        f"split {reading['split']}; {arm}'s share of decided pairs {pct(reading['share'])} ({pct(reading['low'])} to {pct(reading['high'])}); leaving one repository out "
        f"{pct(reading['leave_one_out_low'])} to {pct(reading['leave_one_out_high'])}; the outside labeller alone {pct(reading['outside_share'])}.", "",
        f"- Valid task runs where both ran ({v['tasks']} tasks): {arm} {pct(v['arm'])}, N {pct(v['none'])}.",
        f"- By labeller: " + "; ".join(f"{labeller} {reading['by_labeller'][labeller]}" for labeller in LABELLERS) + ".",
        f"- Cleanups: {c['status']}; median changed lines {num(c['median_lines'], 0)}, mean score gain of the cleaned files {num(c['mean_score_gain'], 1)}, "
        f"cleanup cost US${c['cost_usd']:.2f} in all.",
        f"- Medians over {m['tasks']} tasks valid on both sides ({arm} / N): turns {num(m['turns_arm'], 0)} / {num(m['turns_none'], 0)}, output tokens "
        f"{num(m['output_tokens_arm'], 0)} / {num(m['output_tokens_none'], 0)}, seconds {num(m['seconds_arm'], 0)} / {num(m['seconds_none'], 0)}, failed test runs before the "
        f"first pass {num(m['failed_test_runs_arm'], 1)} / {num(m['failed_test_runs_none'], 1)}, changed lines {num(m['changed_lines_arm'], 0)} / {num(m['changed_lines_none'], 0)}, "
        f"cost with the cleanup's own cost US${num(m['total_cost_arm'])} / US${num(m['total_cost_none'])}.",
        f"- Complexity per function of the files the task changed, end minus start, {arm} minus N: {num(x['difference'])} ({num(x['low'])} to {num(x['high'])}) over {x['tasks']} tasks.", ""]


def report(r):
    lines = ["# S1: the next change on cleaned code", "", "Written by s1_analyze.py from the committed data; rules in PREREGISTRATION-S1.md.", "",
             f"{r['tasks']} tasks. Rows by arm and status: {r['runs']}. Agent cost in all US${r['agent_cost_usd']:.2f} at list price.", ""]
    for arm in ARMS:
        lines += arm_lines(arm, r["arms"][arm])
    lines += ["## Labelling", ""]
    lines += [f"- {labeller} ({', '.join(l['models']) or 'no calls'}): {l['calls']} calls, {l['failed']} failed, {l['minutes']} minutes, US${l['cost_usd']:.2f} reported."
              for labeller, l in r["labelling"].items()]
    return "\n".join(lines) + "\n"


def main():
    result = analyze()
    (HERE / "results-s1.json").write_text(json.dumps(result, indent=2) + "\n")
    (HERE / "results-s1.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
