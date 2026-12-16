"""S2, analysis (PREREGISTRATION-S2.md): does a cleanup made from MergeGrade's findings leave the next
change better than a cleanup made from a plain instruction?

Reads s1-tasks.csv, s1-runs.csv (arms N and C, run on 15 December), s2-runs.csv (arms G and GT, and
the day check's N2 and C2), s2-pair-items.csv, s2-pair-<labeller>.csv, s2-pair-calls-<labeller>.csv,
s1-complexity.csv, s2-complexity.csv and s2-kept.csv. Writes results-s2.md and results-s2.json.

  python3 s2_analyze.py        the whole analysis
  python3 s2_analyze.py day    only the day check, printed (no file written)
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import median

import s1_analyze as s1

HERE = Path(__file__).resolve().parent
SEED = 20261223
WIN = 0.60
VALID_MARGIN = 0.05
NEED_READ, NEED_DECIDED, NEED_OUTSIDE = 20, 20, 10
LABELLERS, OUTSIDE = s1.LABELLERS, s1.OUTSIDE
COMPARISONS = {"C-G": ("C", "G"), "C-GT": ("C", "GT"), "G-N": ("G", "N"), "GT-N": ("GT", "N")}
PRIMARY = "C-G"
ARMS = {"N": "no cleanup (S1's runs)", "C": "cleaned with MergeGrade's fix prompt (S1's runs)", "G": "cleaned with the plain instruction",
        "GT": "cleaned with the plain instruction that asks for a thorough cleanup"}
ARM_FILE = {"N": "s1-runs.csv", "C": "s1-runs.csv", "G": "s2-runs.csv", "GT": "s2-runs.csv", "N2": "s2-runs.csv", "C2": "s2-runs.csv"}
DAY = {"N2": "N", "C2": "C"}       # the day check's arm → S1's arm it repeats
DAY_LOW, DAY_HIGH = 0.8, 1.25      # cost on this day over cost on S1's day, geometric mean
DAY_DIFFER = 2                     # rows whose validity differs between the two days
SIZE_MATCH = 0.5                   # GT's median cleanup size as a share of C's
NUMBERS = ("turns", "cost_usd", "changed_lines", "total_cost")

number, valid, majority = s1.number, s1.valid, s1.majority


def load_runs(read=s1.read_csv):
    """{(task, arm): row}, each arm from the file its runs are in."""
    return {(row["task"], row["arm"]): row for name in sorted(set(ARM_FILE.values())) for row in read(name) if ARM_FILE.get(row["arm"]) == name}


# --- the day check -------------------------------------------------------------------------------

def cleanup_lines(run):
    """Lines the cleanup added and deleted, for a row whose cleanup left a state the task ran on."""
    if run is None or run["status"] not in s1.RAN:
        return None
    added, deleted = number(run.get("cleanup_added")), number(run.get("cleanup_deleted"))
    return None if added is None or deleted is None else added + deleted


def day_check(runs):
    """S1's arms run again on a few tasks, against the same rows of 15 December."""
    rows, logs = [], []
    for (task, arm), new in sorted(runs.items()):
        old = runs.get((task, DAY.get(arm)))
        if old is None:
            continue
        costs = [number(run["cost_usd"]) if valid(run) else None for run in (new, old)]
        priced = all(cost is not None and cost > 0 for cost in costs)
        if priced:
            logs.append(math.log(costs[0] / costs[1]))
        rows.append({"task": task, "arm": DAY[arm], "valid_then": valid(old), "valid_now": valid(new), "status_then": old["status"], "status_now": new["status"],
                     "cost_then": costs[1], "cost_now": costs[0], "cleanup_lines_then": cleanup_lines(old), "cleanup_lines_now": cleanup_lines(new)})
    differ = sum(row["valid_then"] != row["valid_now"] for row in rows)
    ratio = math.exp(sum(logs) / len(logs)) if logs else None
    if not rows:
        verdict = "not run"
    elif differ >= DAY_DIFFER or (ratio is not None and not DAY_LOW <= ratio <= DAY_HIGH):
        verdict = "flagged"
    elif ratio is None:
        verdict = "none (no pair valid and priced on both days)"
    else:
        verdict = "ok"
    return {"rows": rows, "priced_pairs": len(logs), "cost_ratio": ratio, "validity_differs": differ, "verdict": verdict}


# --- the pair reading ----------------------------------------------------------------------------

def validity(runs, x, y, tasks):
    """Valid share of each side over the tasks where both task runs ran."""
    both = [task for task in tasks if all(runs.get((task, arm), {}).get("status") in s1.RAN for arm in (x, y))]
    rate = lambda arm: sum(valid(runs[(task, arm)]) for task in both) / len(both) if both else None
    return {"tasks": len(both), x: rate(x), y: rate(y)}


def pair_rows(items, read, comparison, repo_of):
    """One row per pair that two or more labellers read: the majority and the outside labeller's answer."""
    rows = []
    for item in items:
        given = [read[labeller][item["item"]] for labeller in LABELLERS if item["item"] in read[labeller]]
        if item["comparison"] == comparison and len(given) >= 2:
            rows.append({"task": item["task"], "repo": repo_of[item["task"]], "outcome": majority(given), "outside": read[OUTSIDE].get(item["item"])})
    return rows


def share_of(x, y, key="outcome"):
    def statistic(rows):
        counts = Counter(row[key] for row in rows)
        return counts[x] / (counts[x] + counts[y]) if counts[x] + counts[y] else None
    return statistic


def interval(rows, statistic):
    return s1.resampled(rows, statistic, seed=SEED)


def no_less_valid(rates, winner, loser):
    return rates[winner] is None or rates[loser] is None or rates[winner] >= rates[loser] - VALID_MARGIN


def reading_verdict(rows, x, y, rates):
    counts = Counter(row["outcome"] for row in rows)
    if len(rows) < NEED_READ:
        return "none (too few pairs read)"
    if counts["same"] >= len(rows) / 2:
        return "no practical difference"
    if counts[x] + counts[y] < NEED_DECIDED:
        return "none (too few decided pairs)"
    value, (low, high), loo = share_of(x, y)(rows), interval(rows, share_of(x, y)), s1.leave_one_out(rows, share_of(x, y))
    outside_counts = Counter(row["outside"] for row in rows)
    outside = share_of(x, y, "outside")(rows) if outside_counts[x] + outside_counts[y] >= NEED_OUTSIDE else None
    if None in (low, high, loo[0], loo[1], outside):
        return "not shown"
    if value >= WIN and low > 0.5 and loo[0] > 0.5 and outside > 0.5:
        return f"{x} better" if no_less_valid(rates, x, y) else f"{x} better at a cost"
    if value <= 1 - WIN and high < 0.5 and loo[1] < 0.5 and outside < 0.5:
        return f"{y} better" if no_less_valid(rates, y, x) else f"{y} better at a cost"
    return "not shown"


def reading_result(items, read, comparison, repo_of, rates):
    x, y = COMPARISONS[comparison]
    rows = pair_rows(items, read, comparison, repo_of)
    counts = Counter(row["outcome"] for row in rows)
    low, high = interval(rows, share_of(x, y))
    loo = s1.leave_one_out(rows, share_of(x, y))
    mine = [item for item in items if item["comparison"] == comparison]
    by_labeller = {labeller: dict(Counter(read[labeller][item["item"]] for item in mine if item["item"] in read[labeller])) for labeller in LABELLERS}
    first = dict(Counter(item["first"] for item in mine))
    return {"x": x, "y": y, "read": len(rows), "x_wins": counts[x], "y_wins": counts[y], "same": counts["same"], "split": counts["split"],
            "share": share_of(x, y)(rows), "low": low, "high": high, "leave_one_out_low": loo[0], "leave_one_out_high": loo[1],
            "outside_share": share_of(x, y, "outside")(rows), "by_labeller": by_labeller, "shown_first": first, "validity": rates,
            "verdict": reading_verdict(rows, x, y, rates)}


# --- the size of the cleanup ---------------------------------------------------------------------

def size_match(runs, tasks, arm="GT", against="C"):
    """Whether the thorough plain cleanup came near the fix prompt's in changed lines: medians over
    the tasks where both cleanups left a state."""
    pairs = [(cleanup_lines(runs.get((task, arm))), cleanup_lines(runs.get((task, against)))) for task in tasks]
    pairs = [pair for pair in pairs if None not in pair]
    if not pairs:
        return {"tasks": 0, "median_arm": None, "median_against": None, "matched": None}
    mine, theirs = median(pair[0] for pair in pairs), median(pair[1] for pair in pairs)
    return {"tasks": len(pairs), "median_arm": mine, "median_against": theirs, "matched": mine >= SIZE_MATCH * theirs}


def size_thirds(rows, runs, x, y):
    """The comparison's read pairs in three groups by how many more lines x's cleanup changed than
    y's (smallest difference first; ties by task), with the outcomes in each."""
    sized = []
    for row in rows:
        lines = [cleanup_lines(runs.get((row["task"], arm))) for arm in (x, y)]
        if None not in lines:
            sized.append({**row, "more": lines[0] - lines[1]})
    sized.sort(key=lambda row: (row["more"], row["task"]))
    thirds = []
    for third in range(3):
        group = [row for i, row in enumerate(sized) if i * 3 // len(sized) == third]
        counts = Counter(row["outcome"] for row in group)
        thirds.append({"pairs": len(group), "more_low": group[0]["more"] if group else None, "more_high": group[-1]["more"] if group else None,
                       "x_wins": counts[x], "y_wins": counts[y], "same": counts["same"], "split": counts["split"]})
    return thirds


# --- reported beside the verdicts ----------------------------------------------------------------

def measure(run, name):
    return number(run.get("cost_usd")) if name == "cost_usd" else s1.measure(run, name)


def medians(runs, tasks):
    """Medians of each read arm over the tasks whose task runs are valid in all four."""
    everywhere = [task for task in tasks if all(valid(runs.get((task, arm))) for arm in ARMS)]
    out = {"tasks": len(everywhere)}
    for arm in ARMS:
        for name in NUMBERS:
            values = [measure(runs[(task, arm)], name) for task in everywhere]
            values = [value for value in values if value is not None]
            out[f"{name}_{arm}"] = median(values) if values else None
    return out


def kept_summary(rows, set_name, arm):
    """What the export comparison (mergegrade-analyzer's kept check) said of one arm's cleanups."""
    mine = [row for row in rows if row["set"] == set_name and row["arm"] == arm]
    ok = [row for row in mine if row["status"] == "ok"]
    count = lambda row, name: int(number(row.get(name)) or 0)
    lost = lambda row: count(row, "exports_removed") + count(row, "exports_changed")
    with_exports = [row for row in ok if count(row, "exports_base") > 0]
    return {"cleanups": len(mine), "compared": len(ok), "with_exports": len(with_exports),
            "all_kept": sum(lost(row) == 0 and count(row, "exports_unverified") == 0 for row in with_exports),
            "lost_some": sum(lost(row) > 0 for row in with_exports),
            "exports_base": sum(count(row, "exports_base") for row in ok), "exports_same": sum(count(row, "exports_same") for row in ok),
            "exports_removed": sum(count(row, "exports_removed") for row in ok), "exports_changed": sum(count(row, "exports_changed") for row in ok),
            "exports_unverified": sum(count(row, "exports_unverified") for row in ok),
            "with_files_not_compared": sum(count(row, "not_compared") > 0 for row in ok)}


def labelling(labeller):
    calls = s1.read_csv(f"s2-pair-calls-{labeller}.csv")
    return {"calls": len(calls), "failed": sum(call["status"] != "ok" for call in calls), "models": sorted({call["model"] for call in calls}),
            "minutes": round(sum(float(call["seconds"]) for call in calls) / 60, 1), "cost_usd": round(sum(float(call["cost_usd"] or 0) for call in calls), 2)}


# --- the whole analysis --------------------------------------------------------------------------

def analyze():
    repo_of = {task["task"]: task["repo"] for task in s1.read_csv("s1-tasks.csv")}
    tasks = list(repo_of)
    runs = load_runs()
    items = s1.read_csv("s2-pair-items.csv")
    read = {labeller: {row["item"]: row["better"] for row in s1.read_csv(f"s2-pair-{labeller}.csv") if row["status"] == "ok" and row["better"]}
            for labeller in LABELLERS}
    change = s1.complexity_change([row for row in s1.read_csv("s1-complexity.csv") if row["arm"] in ("N", "C")] + s1.read_csv("s2-complexity.csv"))
    kept = s1.read_csv("s2-kept.csv")
    new = [run for (_, arm), run in runs.items() if ARM_FILE[arm] == "s2-runs.csv"]
    result = {"tasks": len(tasks), "runs": dict(Counter(f"{arm} {run['status']}" for (_, arm), run in runs.items() if arm in ARMS or arm in DAY)),
              "agent_cost_usd": round(sum((number(run["cost_usd"]) or 0) + (number(run.get("cleanup_cost_usd")) or 0) for run in new), 2),
              "day_check": day_check(runs), "readings": {}, "size_match": size_match(runs, tasks),
              "cleanups": {arm: s1.cleanups(runs, arm) for arm in ("C", "G", "GT")}, "medians": medians(runs, tasks),
              "complexity": {arm: s1.complexity_result(change, runs, arm, tasks) for arm in ("C", "G", "GT")},
              "kept": {"s1 C": kept_summary(kept, "s1", "C"), "s1 E": kept_summary(kept, "s1", "E"), "s2 G": kept_summary(kept, "s2", "G"), "s2 GT": kept_summary(kept, "s2", "GT")},
              "labelling": {labeller: labelling(labeller) for labeller in LABELLERS}}
    for name, (x, y) in COMPARISONS.items():
        reading = reading_result(items, read, name, repo_of, validity(runs, x, y, tasks))
        if y != "N":
            reading["size_thirds"] = size_thirds(pair_rows(items, read, name, repo_of), runs, x, y)
        result["readings"][name] = reading
    return result


# --- the report ----------------------------------------------------------------------------------

pct, num = s1.pct, s1.num


def reading_lines(name, r, size):
    x, y = r["x"], r["y"]
    note = ""
    if name == "C-GT" and size["matched"] is False:
        note = " GT did not come near C's cleanup size (below), so this is not read as a comparison at equal size."
    lines = [
        f"## {x} against {y}" + (" (the comparison the verdict is on)" if name == PRIMARY else " (beside it)"), "",
        f"**{r['verdict']}.**{note} {r['read']} pairs: {x} {r['x_wins']}, {y} {r['y_wins']}, same {r['same']}, split {r['split']}; {x}'s share of decided pairs "
        f"{pct(r['share'])} ({pct(r['low'])} to {pct(r['high'])}); leaving one repository out {pct(r['leave_one_out_low'])} to {pct(r['leave_one_out_high'])}; "
        f"the outside labeller alone {pct(r['outside_share'])}.", "",
        f"- Valid task runs where both ran ({r['validity']['tasks']} tasks): {x} {pct(r['validity'][x])}, {y} {pct(r['validity'][y])}.",
        "- By labeller: " + "; ".join(f"{labeller} {r['by_labeller'][labeller]}" for labeller in LABELLERS) + ".",
        f"- Shown first to Claude Code and the outside labeller: {r['shown_first']}."]
    for i, third in enumerate(r.get("size_thirds", []), 1):
        lines.append(f"- Third {i} by how many more lines {x}'s cleanup changed ({num(third['more_low'], 0)} to {num(third['more_high'], 0)}): {third['pairs']} pairs, "
                     f"{x} {third['x_wins']}, {y} {third['y_wins']}, same {third['same']}, split {third['split']}.")
    return lines + [""]


def report(r):
    day, size, m = r["day_check"], r["size_match"], r["medians"]
    lines = ["# S2: MergeGrade's fix prompt against a plain cleanup instruction", "",
             "Written by s2_analyze.py from the committed data; rules in PREREGISTRATION-S2.md.", "",
             f"{r['tasks']} tasks. Rows by arm and status: {r['runs']}. Agent cost of the new runs US${r['agent_cost_usd']:.2f} at list price.", "",
             "## Day check", "",
             f"**{day['verdict']}.** {len(day['rows'])} rows run again; cost on this day over cost on 15 December, geometric mean {num(day['cost_ratio'])} over "
             f"{day['priced_pairs']} rows valid on both days; validity differs in {day['validity_differs']}.", ""]
    for name in COMPARISONS:
        lines += reading_lines(name, r["readings"][name], size)
    lines += ["## The cleanups", "",
              f"- GT against C in changed lines, medians over {size['tasks']} tasks: {num(size['median_arm'], 0)} against {num(size['median_against'], 0)}; "
              f"near C's size (half or more): {size['matched']}."]
    lines += [f"- {arm}: {c['status']}; median changed lines {num(c['median_lines'], 0)}, mean score gain of the cleaned files {num(c['mean_score_gain'], 1)}, "
              f"cleanup cost US${c['cost_usd']:.2f} in all." for arm, c in r["cleanups"].items()]
    lines += [f"- Exports, {name}: {k['compared']} of {k['cleanups']} cleanups compared, {k['with_exports']} with exports at the base, all kept in {k['all_kept']}, "
              f"some removed or changed in {k['lost_some']}; names at the base {k['exports_base']}, same {k['exports_same']}, removed {k['exports_removed']}, "
              f"signature changed {k['exports_changed']}, not verified {k['exports_unverified']}; cleanups with a file not compared {k['with_files_not_compared']}."
              for name, k in r["kept"].items()]
    lines += ["", "## The task runs", "", f"Medians over {m['tasks']} tasks valid in all four arms:", ""]
    lines += [f"- {arm}: turns {num(m[f'turns_{arm}'], 0)}, cost US${num(m[f'cost_usd_{arm}'])}, changed lines {num(m[f'changed_lines_{arm}'], 0)}, "
              f"cost with the cleanup's own US${num(m[f'total_cost_{arm}'])}." for arm in ARMS]
    lines += [f"- Complexity per function of the files the task changed, end minus start, {arm} minus N: {num(x['difference'])} ({num(x['low'])} to {num(x['high'])}) "
              f"over {x['tasks']} tasks." for arm, x in r["complexity"].items()]
    lines += ["", "## Labelling", ""]
    lines += [f"- {labeller} ({', '.join(l['models']) or 'no calls'}): {l['calls']} calls, {l['failed']} failed, {l['minutes']} minutes, US${l['cost_usd']:.2f} reported."
              for labeller, l in r["labelling"].items()]
    return "\n".join(lines) + "\n"


def main():
    if sys.argv[1:] == ["day"]:
        return print(json.dumps(day_check(load_runs()), indent=2))
    result = analyze()
    (HERE / "results-s2.json").write_text(json.dumps(result, indent=2) + "\n")
    (HERE / "results-s2.md").write_text(report(result))
    return print(report(result))


if __name__ == "__main__":
    main()
