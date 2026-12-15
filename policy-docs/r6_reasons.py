"""R6, post hoc and descriptive only: what the labellers' one-sentence reasons cite.

Written after the readings were in (not preregistered); it changes no verdict.
Counts, per comparison and labeller, the reasons that speak of the change's scope
(focused, unrelated refactor, beyond the task) and of a diff cut at the length cap,
and the F against R outcome by the size of F's second turn.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = re.compile(
    r"unrelated|focused|scope|unrequested|beyond the task|off-task|minimal|didn.t ask|not needed"
    r"|small diff|smaller",
    re.I,
)
CUT = re.compile(r"truncat|shown diff|not shown|never shows|doesn.t visibly", re.I)


def load(name, key):
    with open(HERE / name, newline="") as f:
        return {key(r): r for r in csv.DictReader(f)}


def outcome(item, claude, aside):
    return claude[item]["better"] if claude[item]["better"] == aside[item]["better"] else "split"


def reason_counts(items, claude, aside):
    lines = ["| comparison | labeller | picks | reasons citing scope | reasons citing a cut diff |", "|---|---|---|---|---|"]
    for comp in ("FR", "FS", "RFR", "RN"):
        ids = [i for i, it in items.items() if it["comparison"] == comp]
        for name, answers in (("Claude Code", claude), ("Aside", aside)):
            picks = {}
            for i in ids:
                picks[answers[i]["better"]] = picks.get(answers[i]["better"], 0) + 1
            shown = ", ".join(f"{k} {v}" for k, v in sorted(picks.items()))
            scope = sum(1 for i in ids if SCOPE.search(answers[i]["reason"]))
            cut = sum(1 for i in ids if CUT.search(answers[i]["reason"]))
            lines.append(f"| {comp} | {name} | {shown} | {scope} of {len(ids)} | {cut} |")
    return lines


def by_turn_size(items, claude, aside, runs):
    ids = [i for i, it in items.items() if it["comparison"] == "FR"]
    rows = sorted(
        (int(runs[(items[i]["task"], "F")]["turn_added"]) + int(runs[(items[i]["task"], "F")]["turn_deleted"]), outcome(i, claude, aside))
        for i in ids
    )
    lines = ["| F's second turn, changed lines | F | R | labellers differ |", "|---|---|---|---|"]
    for lo in range(0, len(rows), 10):
        seg = rows[lo : lo + 10]
        count = {k: sum(1 for _, o in seg if o == k) for k in ("F", "R", "split")}
        lines.append(f"| {seg[0][0]} to {seg[-1][0]} | {count['F']} | {count['R']} | {count['split']} |")
    wins = [i for i in ids if outcome(i, claude, aside) == "R"]
    both = sum(1 for i in wins if SCOPE.search(claude[i]["reason"]) and SCOPE.search(aside[i]["reason"]))
    lines.append("")
    lines.append(f"Of the {len(wins)} pairs both labellers gave to R, both reasons cite scope in {both}.")
    return lines


def main():
    items = load("r6-pair-items.csv", lambda r: r["item"])
    claude = load("r6-pair-claude.csv", lambda r: r["item"])
    aside = load("r6-pair-aside.csv", lambda r: r["item"])
    runs = load("r6-runs.csv", lambda r: (r["task"], r["arm"]))
    out = reason_counts(items, claude, aside) + [""] + by_turn_size(items, claude, aside, runs)
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
