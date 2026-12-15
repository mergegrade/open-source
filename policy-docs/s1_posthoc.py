"""S1, after the fact: checks that were not preregistered. No verdict comes from this file.

    python3 s1_posthoc.py   ->  results-s1-posthoc.md

1. E against N without task U08 (the one row corrected under Amendment 5).
2. Position: how often each labeller picked the cleaned arm when it stood first and when second.
3. The majority outcome by the position the pair had for claude and codex (aside saw the reverse).
4. The majority outcome per repository, and how many pairs were unanimous.
5. What the reasons for the cleaned arm talk about (a word list, counted per reason).
"""
import re
from collections import Counter
from pathlib import Path

import s1_analyze as a

HERE = Path(__file__).parent
STRUCTURE = re.compile(r"split|separat|extract|helper|module|isolat|centrali[sz]|reus|duplicat|focused|small", re.I)


def load():
    repo_of = {task["task"]: task["repo"] for task in a.read_csv("s1-tasks.csv")}
    runs = {(run["task"], run["arm"]): run for run in a.read_csv("s1-runs.csv")}
    items = a.read_csv("s1-pair-items.csv")
    rows = {labeller: {row["item"]: row for row in a.read_csv(f"s1-pair-{labeller}.csv") if row["status"] == "ok" and row["better"]}
            for labeller in a.LABELLERS}
    read = {labeller: {item: row["better"] for item, row in answers.items()} for labeller, answers in rows.items()}
    return repo_of, runs, items, rows, read


def without_task(task, repo_of, runs, items, read):
    """E's two results with one task left out."""
    kept = {name: repo for name, repo in repo_of.items() if name != task}
    cost = a.cost_result(runs, "E", kept)
    reading = a.reading_result([item for item in items if item["task"] != task], read, "E", kept, cost["validity"])
    return cost, reading


def cleaned_first(item, labeller):
    """Whether the cleaned arm stood first for this labeller (aside sees the reverse order)."""
    first = item["second"] if labeller == "aside" else item["first"]
    return first != "N"


def position_table(items, read):
    table = Counter()
    for item in items:
        for labeller in a.LABELLERS:
            answer = read[labeller].get(item["item"])
            if answer:
                pick = answer if answer in ("N", "same") else "cleaned"
                table[(item["comparison"], labeller, cleaned_first(item, labeller), pick)] += 1
    return table


def majority_by(items, read, repo_of, key):
    table = Counter()
    for item in items:
        given = [read[labeller][item["item"]] for labeller in a.LABELLERS if item["item"] in read[labeller]]
        outcome = a.majority(given)
        outcome = outcome if outcome in ("N", "same", "split") else "cleaned"
        table[(item["comparison"], key(item), outcome)] += 1
        if len(set(given)) == 1:
            table[(item["comparison"], key(item), "unanimous")] += 1
    return table


def reason_words(items, rows):
    """Per comparison and pick: reasons counted, and those that use a word about structure."""
    counts = Counter()
    for item in items:
        for labeller in a.LABELLERS:
            row = rows[labeller].get(item["item"])
            if row and row["better"] != "same":
                pick = "N" if row["better"] == "N" else "cleaned"
                counts[(item["comparison"], pick, "reasons")] += 1
                counts[(item["comparison"], pick, "structure")] += bool(STRUCTURE.search(row["reason"]))
    return counts


def share(yes, no):
    return "n/a" if yes + no == 0 else f"{100 * yes / (yes + no):.1f}%"


def report():
    repo_of, runs, items, rows, read = load()
    cost, reading = without_task("U08", repo_of, runs, items, read)
    out = ["# S1, after the fact", "",
           "Written by s1_posthoc.py from the committed data. Nothing here was preregistered and nothing here is a verdict; the verdicts are in results-s1.md.", "",
           "## E against N without task U08 (Amendment 5)", "",
           f"- Cost: {cost['verdict']}. {cost['pairs']} valid pairs, geometric mean {a.num(cost['ratio'])} ({a.num(cost['low'])} to {a.num(cost['high'])}).",
           f"- Reading: {reading['verdict']}. {reading['read']} pairs: E {reading['arm']}, N {reading['none']}, same {reading['same']}, split {reading['split']}; "
           f"E's share of decided pairs {a.pct(reading['share'])} ({a.pct(reading['low'])} to {a.pct(reading['high'])}).", "",
           "## Position", "",
           "Picks of the cleaned arm / N / same, by where the cleaned arm stood for that labeller.", "",
           "| comparison | labeller | cleaned arm first | cleaned arm second |", "|---|---|---|---|"]
    table = position_table(items, read)
    for comparison in ("CN", "EN"):
        for labeller in a.LABELLERS:
            cells = []
            for first in (True, False):
                cleaned, none, same = (table[(comparison, labeller, first, pick)] for pick in ("cleaned", "N", "same"))
                cells.append(f"{cleaned} / {none} / {same} ({share(cleaned, none)})")
            out.append(f"| {comparison} | {labeller} | {cells[0]} | {cells[1]} |")
    out += ["", "## The majority outcome by position (as claude and codex saw the pair; aside saw the reverse)", "",
            "| comparison | position | cleaned | N | same | split | cleaned's share of decided |", "|---|---|---|---|---|---|---|"]
    by_position = majority_by(items, read, repo_of, lambda item: "cleaned arm first" if item["first"] != "N" else "cleaned arm second")
    by_repo = majority_by(items, read, repo_of, lambda item: repo_of[item["task"]])
    for comparison in ("CN", "EN"):
        for position in ("cleaned arm first", "cleaned arm second"):
            c = [by_position[(comparison, position, outcome)] for outcome in ("cleaned", "N", "same", "split")]
            out.append(f"| {comparison} | {position} | {c[0]} | {c[1]} | {c[2]} | {c[3]} | {share(c[0], c[1])} |")
    out += ["", "## The majority outcome per repository", "",
            "| comparison | repository | cleaned | N | same | split | unanimous pairs |", "|---|---|---|---|---|---|---|"]
    for comparison in ("CN", "EN"):
        for repo in sorted(set(repo_of.values())):
            c = [by_repo[(comparison, repo, outcome)] for outcome in ("cleaned", "N", "same", "split", "unanimous")]
            out.append(f"| {comparison} | {repo} | {c[0]} | {c[1]} | {c[2]} | {c[3]} | {c[4]} |")
    words = reason_words(items, rows)
    out += ["", "## What the reasons talk about", "",
            f"Reasons that use a word about structure (`{STRUCTURE.pattern}`), of all reasons given for that pick.", ""]
    for comparison in ("CN", "EN"):
        for pick in ("cleaned", "N"):
            total, hits = words[(comparison, pick, "reasons")], words[(comparison, pick, "structure")]
            out.append(f"- {comparison}, picked {pick}: {hits} of {total}")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (HERE / "results-s1-posthoc.md").write_text(report())
    print(report())
