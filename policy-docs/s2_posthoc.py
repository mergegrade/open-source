"""Checks made after S2's results were known. Descriptive, not verdicts.

Usage: python3 s2_posthoc.py   (writes results-s2-posthoc.md)

Two questions the registered analysis does not ask: does cleaning first help more where the files
scored lower at the start, and does the cleanup that gained more score read better?
"""
import csv
from collections import Counter

from s1_analyze import majority

LABELLERS = ("claude", "aside", "codex")


def outcomes(prefix):
    """Majority outcome of every pair of one study, keyed by (comparison, task)."""
    items = list(csv.DictReader(open(f"{prefix}-pair-items.csv")))
    read = {name: {row["item"]: row["better"] for row in csv.DictReader(open(f"{prefix}-pair-{name}.csv"))} for name in LABELLERS}
    return {(item["comparison"], item["task"]): majority([read[name][item["item"]] for name in LABELLERS if item["item"] in read[name]]) for item in items}


def runs(path):
    return {(row["task"], row["arm"]): row for row in csv.DictReader(open(path))}


def gain(row):
    return float(row["cleanup_score_after"]) - float(row["cleanup_score_start"])


def count_line(label, results, x, y):
    counts = Counter(results)
    return f"- {label}: {x} {counts[x]}, {y} {counts[y]}, same or split {len(results) - counts[x] - counts[y]}."


def by_start(tasks, start, pairs, comparison, x, y, parts=3):
    size = len(tasks) // parts
    for index in range(parts):
        part = tasks[index * size:(index + 1) * size]
        label = f"{comparison}, start score {start[part[0]]:.1f} to {start[part[-1]]:.1f}"
        yield count_line(label, [pairs.get((comparison, task)) for task in part], x, y)


def by_gain(tasks, rows, pairs, comparison, x, y):
    ordered = sorted(tasks, key=lambda task: gain(rows[(task, x)]))
    half = len(ordered) // 2
    for name, part in (("smaller", ordered[:half]), ("larger", ordered[half:])):
        low, high = gain(rows[(part[0], x)]), gain(rows[(part[-1], x)])
        yield count_line(f"{comparison}, {name} score gain of {x}'s cleanup ({low:.1f} to {high:.1f})", [pairs.get((comparison, task)) for task in part], x, y)


def higher_gain_wins(tasks, s1_rows, s2_rows, pairs):
    counts = Counter()
    for task in tasks:
        c, gt = gain(s1_rows[(task, "C")]), gain(s2_rows[(task, "GT")])
        outcome = pairs.get(("C-GT", task))
        counts["C gained more"] += c > gt
        if outcome in ("C", "GT"):
            counts["won" if outcome == ("C" if c > gt else "GT") else "lost"] += 1
    return f"- C against GT: C's cleanup gained more score in {counts['C gained more']} of {len(tasks)} tasks; the cleanup that gained more was preferred in {counts['won']} pairs and the other in {counts['lost']}."


def report():
    s1_pairs, s2_pairs = outcomes("s1"), outcomes("s2")
    s1_rows, s2_rows = runs("s1-runs.csv"), runs("s2-runs.csv")
    start = {task: float(row["cleanup_score_start"]) for (task, arm), row in s1_rows.items() if arm == "C"}
    tasks = sorted(start, key=start.get)
    lines = ["# S2: checks after the fact", "", "Written by s2_posthoc.py. Descriptive, made after the results were known; not verdicts.", "",
             "## Does cleaning first help more where the files scored lower?", "",
             "Tasks in thirds by the mean score of the task's files before any cleanup; majority of the three labellers.", ""]
    lines += by_start(tasks, start, s1_pairs, "CN", "C", "N")
    lines += by_start(tasks, start, s2_pairs, "GT-N", "GT", "N")
    lines += by_start(tasks, start, s2_pairs, "G-N", "G", "N")
    lines += ["", "## Does the cleanup that gained more score read better?", ""]
    lines += by_gain(tasks, s1_rows, s1_pairs, "CN", "C", "N")
    lines += by_gain(tasks, s2_rows, s2_pairs, "GT-N", "GT", "N")
    lines += by_gain(tasks, s2_rows, s2_pairs, "G-N", "G", "N")
    lines += [higher_gain_wins(tasks, s1_rows, s2_rows, s2_pairs), ""]
    return "\n".join(lines)


if __name__ == "__main__":
    open("results-s2-posthoc.md", "w").write(report())
    print(report())
