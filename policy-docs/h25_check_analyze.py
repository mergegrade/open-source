"""H25 Amendment 1, analysis (H25-AMENDMENT-1.md): can the readers pick an unedited version, and do
H25's and R6's verdicts hold with a reader from another model family?

Reads h25-check-items.csv, h25-check-<labeller>.csv, h25-check-calls-<labeller>.csv, h25-items.csv,
h25-read-<labeller>.csv, r6-pair-items.csv, r6-pair-<labeller>.csv, r5-tasks.csv and
../grader-validity/h15-runs.csv. Writes results-h25-check.md and results-h25-check.json.
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261221
ROUNDS = 2000
DETECT = 0.80  # share of worse-made variants a reader must turn down
CREDIT = 0.20  # share of neutral edits a reader may call an improvement
WIN = 0.60
WORSE, EQUAL, WEAK = ("D1", "D5", "D6"), ("I2", "I3"), ("D3",)
NEED_CONTROL = {"worse": 40, "equal": 30}
LABELLERS = ("claude", "aside", "codex")
OUTSIDE = "codex"
# group: (part, arm, winning answer, losing answer, items read needed, items not "same" needed)
GROUPS = {"W4-P": ("file", "P", "after", "before", 30, 25), "W4-G": ("file", "G", "after", "before", 30, 25),
          "R6-F": ("change", "F", "after", "before", 20, 15), "R6-RF": ("change", "RF", "after", "before", 20, 15),
          "R6-S": ("change", "S", "after", "before", 20, 15), "R6-FR": ("pair", "FR", "R", "F", 20, 15)}
WORDS = {"W4-P": {"win": "H25 holds with an outside reader", "lose": "H25 reversed with an outside reader"},
         "R6-FR": {"win": "R6's verdict holds with an outside reader", "lose": "R6's verdict reversed with an outside reader"}}
NAMES = {"W4-P": "W4 files after the product's fix prompt, public repositories (the outside verdict on H25)",
         "W4-G": "W4 files after the generic instruction, public repositories", "R6-F": "R6 fix-prompt turns after a task without the rules",
         "R6-RF": "R6 fix-prompt turns after a task with the rules", "R6-S": "R6 generic turns after a task without the rules",
         "R6-FR": "R6 pairs, feedback (F) against rules (R): share picking R"}


def read_csv(path):
    return list(csv.DictReader(path.open())) if path.exists() else []


def answers(rows):
    return {row["item"]: row for row in rows if row["status"] == "ok" and row["answer"]}


def share(part, whole):
    return part / whole if whole else None


# --- the control ---------------------------------------------------------------------------------

def control_counts(items, read, kinds):
    """How a labeller answered the control items of `kinds`."""
    counts = Counter(read[item["item"]]["answer"] for item in items if item["part"] == "control" and item["arm"] in kinds and item["item"] in read)
    return {"read": sum(counts.values()), "original": counts["original"], "variant": counts["variant"], "same": counts["same"]}


def control_verdict(worse, equal):
    if worse["read"] < NEED_CONTROL["worse"] or equal["read"] < NEED_CONTROL["equal"]:
        return "none (too few control items read)"
    misses = []
    if worse["original"] / worse["read"] < DETECT:
        misses.append("does not reliably turn down a worse-made version")
    if equal["variant"] / equal["read"] > CREDIT:
        misses.append("calls neutral edits an improvement")
    return "passes" if not misses else "fails: " + "; ".join(misses)


def first_side_share(items, read):
    """Share of A among a labeller's A-or-B answers on the control: a liking for a position."""
    raws = Counter(read[item["item"]]["raw"] for item in items if item["part"] == "control" and item["item"] in read)
    return share(raws["A"], raws["A"] + raws["B"])


def control_result(items, read):
    worse, equal = control_counts(items, read, WORSE), control_counts(items, read, EQUAL)
    return {"worse": worse, "equal": equal, "weak": control_counts(items, read, WEAK),
            "by_kind": {kind: control_counts(items, read, (kind,)) for kind in WORSE + EQUAL + WEAK},
            "turned_down": share(worse["original"], worse["read"]), "credited": share(equal["variant"], equal["read"]),
            "said_same": share(equal["same"], equal["read"]), "first_side": first_side_share(items, read),
            "verdict": control_verdict(worse, equal)}


# --- one reader's verdict on a group -------------------------------------------------------------

def win_share(rows, win, lose):
    counts = Counter(row["answer"] for row in rows)
    return share(counts[win], counts[win] + counts[lose])


def interval(rows, win, lose, seed=SEED, rounds=ROUNDS):
    """Percentile interval of the winning share among answers that are not "same", resampling items."""
    rnd = random.Random(seed)
    shares = [win_share([rnd.choice(rows) for _ in rows], win, lose) for _ in range(rounds)] if rows else []
    shares = sorted(value for value in shares if value is not None)
    return (shares[int(0.025 * len(shares))], shares[min(len(shares) - 1, int(0.975 * len(shares)))]) if shares else (None, None)


def leave_one_out(rows, win, lose):
    shares = [win_share([row for row in rows if row["repo"] != repo], win, lose) for repo in sorted({row["repo"] for row in rows})]
    shares = [value for value in shares if value is not None]
    return (min(shares), max(shares)) if shares else (None, None)


def decide(counts, value, low, high, loo, need_read, need_decided):
    read = sum(counts.values())
    if read < need_read:
        return "none (too few items read)"
    if counts["same"] >= read / 2:
        return "no practical difference"
    if read - counts["same"] < need_decided:
        return "none (too few answers that are not same)"
    if value >= WIN and low > 0.5 and loo[0] > 0.5:
        return "win"
    if value <= 1 - WIN and high < 0.5 and loo[1] < 0.5:
        return "lose"
    return "not shown"


def group_verdict(name, rows, control_passed):
    _, _, win, lose, need_read, need_decided = GROUPS[name]
    counts = Counter(row["answer"] for row in rows)
    value, (low, high), loo = win_share(rows, win, lose), interval(rows, win, lose), leave_one_out(rows, win, lose)
    code = decide(counts, value, low, high, loo, need_read, need_decided)
    words = {"win": f"{win} better", "lose": f"{lose} better", "not shown": "not confirmed" if name in WORDS else "not shown", **WORDS.get(name, {})}
    verdict = words.get(code, code) if control_passed else "none (the outside reader did not pass the control)"
    return {"read": len(rows), "win": counts[win], "lose": counts[lose], "same": counts["same"], "share": value, "low": low, "high": high,
            "leave_one_out_low": loo[0], "leave_one_out_high": loo[1], "by_rule": words.get(code, code), "verdict": verdict}


def group_rows(name, items, read, repo_of):
    part, arm = GROUPS[name][:2]
    return [{"answer": read[item["item"]]["answer"], "repo": repo_of[(part, item["unit"])], "unit": item["unit"]}
            for item in items if item["part"] == part and item["arm"] == arm and item["item"] in read]


def share_difference(rows_p, rows_g, seed=SEED, rounds=ROUNDS):
    """After-share of the fix prompt minus the generic instruction, with a percentile interval."""
    rnd = random.Random(seed)
    point = [win_share(rows, "after", "before") for rows in (rows_p, rows_g)]
    if None in point:
        return {"difference": None, "low": None, "high": None}
    draws = []
    for _ in range(rounds):
        p, g = (win_share([rnd.choice(rows) for _ in rows], "after", "before") for rows in (rows_p, rows_g))
        if p is not None and g is not None:
            draws.append(p - g)
    draws.sort()
    return {"difference": point[0] - point[1], "low": draws[int(0.025 * len(draws))], "high": draws[min(len(draws) - 1, int(0.975 * len(draws)))]}


# --- agreement with the two labellers of the first reading ---------------------------------------

def first_reading():
    """{labeller: {(part, unit, arm): answer}} of H25's reading and of R6's F-against-R pairs."""
    keys = {row["item"]: (row["part"], row["unit"], row["arm"]) for row in read_csv(HERE / "h25-items.csv")}
    pairs = {row["item"]: ("pair", row["task"], row["comparison"]) for row in read_csv(HERE / "r6-pair-items.csv")}
    found = {}
    for labeller in ("claude", "aside"):
        found[labeller] = {keys[row["item"]]: row["answer"] for row in read_csv(HERE / f"h25-read-{labeller}.csv") if row["status"] == "ok"}
        found[labeller].update({pairs[row["item"]]: row["better"] for row in read_csv(HERE / f"r6-pair-{labeller}.csv") if row["status"] == "ok"})
    return found


def agreement(items, read, first):
    """Per part, how often the outside reader's answer equals each first-reading labeller's answer."""
    result = {}
    for part in ("file", "change", "pair"):
        mine = [(read[item["item"]]["answer"], (part, item["unit"], item["arm"])) for item in items if item["part"] == part and item["item"] in read]
        result[part] = {"items": len(mine)}
        for labeller, theirs in first.items():
            both = [(answer, theirs[key]) for answer, key in mine if key in theirs]
            result[part][labeller] = share(sum(a == b for a, b in both), len(both))
    return result


# --- the whole analysis --------------------------------------------------------------------------

def repositories():
    repo_of = {("file", run["file_id"]): run["repo"] for run in read_csv(HERE.parent / "grader-validity" / "h15-runs.csv")}
    for task in read_csv(HERE / "r5-tasks.csv"):
        repo_of[("change", task["task"])] = repo_of[("pair", task["task"])] = task["repo"]
    return repo_of


def labelling(labeller):
    calls = read_csv(HERE / f"h25-check-calls-{labeller}.csv")
    return {"calls": len(calls), "failed": sum(call["status"] != "ok" for call in calls), "models": sorted({call["model"] for call in calls}),
            "minutes": round(sum(float(call["seconds"]) for call in calls) / 60, 1), "cost_usd": round(sum(float(call["cost_usd"] or 0) for call in calls), 2)}


def analyze():
    items = read_csv(HERE / "h25-check-items.csv")
    read = {labeller: answers(read_csv(HERE / f"h25-check-{labeller}.csv")) for labeller in LABELLERS}
    control = {labeller: control_result(items, read[labeller]) for labeller in LABELLERS}
    passed, repo_of = control[OUTSIDE]["verdict"] == "passes", repositories()
    rows = {name: group_rows(name, items, read[OUTSIDE], repo_of) for name in GROUPS}
    return {"control": control, "groups": {name: group_verdict(name, rows[name], passed) for name in GROUPS},
            "fix_prompt_minus_generic": share_difference(rows["W4-P"], rows["W4-G"]),
            "agreement": agreement(items, read[OUTSIDE], first_reading()),
            "labelling": {labeller: labelling(labeller) for labeller in LABELLERS}}


# --- the report ----------------------------------------------------------------------------------

def pct(value):
    return "n/a" if value is None else f"{100 * value:.1f}%"


def control_lines(labeller, c):
    kinds = ", ".join(f"{kind} {k['original']}/{k['variant']}/{k['same']}" for kind, k in c["by_kind"].items())
    return [f"### {labeller}: {c['verdict']}", "",
            f"- Worse-made variants (D1, D5, D6): {c['worse']['read']} read, original picked {c['worse']['original']} ({pct(c['turned_down'])}), "
            f"variant picked {c['worse']['variant']}, same {c['worse']['same']}. The bar is {pct(DETECT)}.",
            f"- Neutral edits (I2, I3): {c['equal']['read']} read, variant picked {c['equal']['variant']} ({pct(c['credited'])}), "
            f"original picked {c['equal']['original']}, same {c['equal']['same']} ({pct(c['said_same'])}). The bar is at most {pct(CREDIT)} for the variant.",
            f"- Comments removed (D3, descriptive): original {c['weak']['original']}, variant {c['weak']['variant']}, same {c['weak']['same']} of {c['weak']['read']}.",
            f"- By kind, original/variant/same: {kinds}.", f"- Version A among A-or-B answers: {pct(c['first_side'])}.", ""]


def group_lines(name, g):
    win, lose = GROUPS[name][2:4]
    lines = [f"### {name}: {g['verdict']}", "", NAMES[name] + ".", "",
             f"- Read {g['read']}: {win} {g['win']}, {lose} {g['lose']}, same {g['same']}.",
             f"- Share of {win} among answers that are not same: {pct(g['share'])} ({pct(g['low'])} to {pct(g['high'])}); "
             f"leaving one repository out {pct(g['leave_one_out_low'])} to {pct(g['leave_one_out_high'])}."]
    if g["verdict"] != g["by_rule"]:
        lines.append(f"- By the counting rule alone: {g['by_rule']}.")
    return lines + [""]


def report(r):
    lines = ["# H25 Amendment 1: a check of the readers", "", "Written by h25_check_analyze.py from the committed readings; rules in H25-AMENDMENT-1.md.", "",
             "## Control: rule-made variants of public files", ""]
    for labeller in LABELLERS:
        lines += control_lines(labeller, r["control"][labeller])
    lines += ["## The outside reader on H25's and R6's items", ""]
    for name in GROUPS:
        lines += group_lines(name, r["groups"][name])
    d = r["fix_prompt_minus_generic"]
    lines += [f"Fix prompt minus generic instruction, share of after: {pct(d['difference'])} ({pct(d['low'])} to {pct(d['high'])}).", "",
              "## Agreement of the outside reader with the first reading", ""]
    lines += [f"- {part}: {a['items']} items, same answer as Claude Code {pct(a['claude'])}, as Aside {pct(a['aside'])}." for part, a in r["agreement"].items()]
    lines += ["", "## Labelling", ""]
    lines += [f"- {labeller} ({', '.join(l['models']) or 'no calls'}): {l['calls']} calls, {l['failed']} failed, {l['minutes']} minutes, "
              f"US${l['cost_usd']:.2f} reported." for labeller, l in r["labelling"].items()]
    return "\n".join(lines) + "\n"


def main():
    result = analyze()
    (HERE / "results-h25-check.json").write_text(json.dumps(result, indent=2) + "\n")
    (HERE / "results-h25-check.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
