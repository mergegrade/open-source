"""R6 analysis: written rules against feedback after the fact (PREREGISTRATION-R6.md).

Reads r5-tasks.csv, r5-runs.csv, r6-runs.csv, r6-pair-items.csv, r6-pair-claude.csv,
r6-pair-aside.csv, the rule readings of R5 and R6, r6-pr-rule.csv and r6-label-calls.csv.
Writes results-r6.md and results-r6.json.
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

from r5_analyze import judged

HERE = Path(__file__).resolve().parent
SEED = 20261218
ROUNDS = 2000
MIN_PAIRS = 20      # readable pairs a comparison needs
MIN_DECIDED = 15    # pairs with a winner both labellers name
WIN = 0.60
GUARD = -0.05
ARMS = ("N", "R", "F", "S", "RF")
FIRST_RUN = {"N": "without", "R": "with"}
STARTS_FROM = {"F": "N", "S": "N", "RF": "R"}
COMPARISONS = {"FR": ("F", "R"), "FS": ("F", "S"), "RFR": ("RF", "R"), "RN": ("R", "N")}
NO_SECOND_TURN = ("no_target", "no_prompt")


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def number(text):
    return float(text) if text not in ("", None) else None


def answers(rows):
    """{item: arm or "same"} for the pairs a labeller read."""
    return {row["item"]: row["better"] for row in rows if row["status"] == "ok" and row["better"]}


def outcomes(items, claude, aside, repo_of):
    """One row per readable pair: winner (an arm) when both labellers name the same version, "same"
    when both say same, "split" otherwise."""
    out = []
    for item in items:
        a, b = claude.get(item["item"]), aside.get(item["item"])
        if a is None or b is None:
            continue
        result = a if a == b else "split"
        out.append({"task": item["task"], "repo": repo_of[item["task"]], "comparison": item["comparison"],
                    "claude": a, "aside": b, "result": result})
    return out


def win_share(rows, arm):
    decided = [r for r in rows if r["result"] not in ("same", "split")]
    return (sum(r["result"] == arm for r in decided) / len(decided)) if decided else None


def interval(rows, arm, seed=SEED, rounds=ROUNDS):
    """Percentile bootstrap over tasks of the share of decided pairs the arm wins."""
    rnd = random.Random(seed)
    values = [v for v in (win_share(rnd.choices(rows, k=len(rows)), arm) for _ in range(rounds)) if v is not None]
    values.sort()
    if not values:
        return None, None
    return values[int(0.025 * len(values))], values[max(int(0.975 * len(values)) - 1, 0)]


def leave_one_out(rows, arm):
    """(lowest, highest) share left when any one repository is dropped; None when a drop leaves no decided pair."""
    shares = [win_share([r for r in rows if r["repo"] != repo], arm) for repo in sorted({r["repo"] for r in rows})]
    return (None, None) if not shares or None in shares else (min(shares), max(shares))


def verdict(rows, x, y, valid):
    """The preregistered verdict for the comparison of arm x against arm y. valid is {arm: share}."""
    count = Counter("decided" if r["result"] not in ("same", "split") else r["result"] for r in rows)
    share = win_share(rows, x)
    low, high = interval(rows, x) if rows else (None, None)
    loo_low, loo_high = leave_one_out(rows, x)
    guard = None if valid.get(x) is None or valid.get(y) is None else valid[x] - valid[y]
    facts = {"pairs": len(rows), "decided": count["decided"], "same": count["same"], "split": count["split"],
             "wins": sum(r["result"] == x for r in rows), "losses": sum(r["result"] == y for r in rows),
             "share": share, "low": low, "high": high, "leave_one_out_low": loo_low, "leave_one_out_high": loo_high,
             "valid_first": valid.get(x), "valid_second": valid.get(y), "valid_difference": guard}
    if len(rows) < MIN_PAIRS:
        return "none", facts
    if count["same"] * 2 >= len(rows):
        return "no practical difference", facts
    if count["decided"] < MIN_DECIDED or share is None or low is None:
        return "none", facts
    if share >= WIN and low > 0.5 and loo_low is not None and loo_low > 0.5:
        return (f"{x} better" if guard is not None and guard >= GUARD else f"{x} better at a cost"), facts
    if share <= 1 - WIN and high < 0.5 and loo_high is not None and loo_high < 0.5:
        return (f"{y} better" if guard is not None and -guard >= GUARD else f"{y} better at a cost"), facts
    return "not shown", facts


def arm_runs():
    """{(task, arm): facts of the run that made the arm's version}. A second-turn arm without a second
    turn (no target file, no prompt) is its first run's version."""
    first = {}
    for row in read_csv("r5-runs.csv"):
        arm = "N" if row["condition"] == "without" else "R"
        if row["status"] in ("ok", "timeout"):
            first[(row["task"], arm)] = {
                "tests_ok": number(row["tests_ok"]), "typecheck_ok": number(row["typecheck_ok"]), "added_lines": number(row["added_lines"]),
                "deleted_lines": number(row["deleted_lines"]), "score": number(row["score_mean"]), "cost_usd": number(row["cost_usd"]) or 0.0,
                "seconds": number(row["seconds"]) or 0.0, "second_turn": False}
    out = dict(first)
    for row in read_csv("r6-runs.csv"):
        start = first.get((row["task"], STARTS_FROM.get(row["arm"])))
        if start is None or row["status"] not in ("ok", "timeout", *NO_SECOND_TURN):
            continue
        if row["status"] in NO_SECOND_TURN:
            out[(row["task"], row["arm"])] = {**start, "second_turn": False, "status": row["status"]}
            continue
        out[(row["task"], row["arm"])] = {
            "tests_ok": number(row["tests_ok"]), "typecheck_ok": number(row["typecheck_ok"]), "added_lines": number(row["added_lines"]),
            "deleted_lines": number(row["deleted_lines"]), "score": number(row["score_after"]), "score_start": number(row["score_start"]),
            "cost_usd": start["cost_usd"] + (number(row["cost_usd"]) or 0.0), "seconds": start["seconds"] + (number(row["seconds"]) or 0.0),
            "turn_cost_usd": number(row["cost_usd"]), "tests_edited": number(row.get("tests_edited")), "second_turn": True, "status": row["status"],
            "ended_blocked": number(row.get("ended_blocked")), "denied_calls": number(row.get("denied_calls"))}
    return out


def is_valid(run):
    """Tests pass and, where the repository has a type check, it passes."""
    return run["tests_ok"] == 1 and run["typecheck_ok"] in (1, None)


def valid_shares(runs, tasks):
    """{arm: share of valid versions} over the tasks that have a version under both arms."""
    return {arm: (sum(is_valid(runs[(t, arm)]) for t in tasks) / len(tasks)) if tasks else None for arm in ARMS
            if all((t, arm) in runs for t in tasks)}


def violations():
    """{(task, arm): {"both": n, "either": n}} from the rule readings of R5 (N, R) and R6 (F, S, RF)."""
    out = {}
    sources = [("r5-judge-items.csv", "r5-judge-claude.csv", "r5-judge-aside.csv", lambda r: "N" if r["condition"] == "without" else "R"),
               ("r6-judge-items.csv", "r6-judge-claude.csv", "r6-judge-aside.csv", lambda r: r["arm"])]
    for items, claude_file, aside_file, arm_of in sources:
        claude, aside = judged(read_csv(claude_file)), judged(read_csv(aside_file))
        for row in read_csv(items):
            if row["item"] in claude and row["item"] in aside:
                a, b = claude[row["item"]], aside[row["item"]]
                out[(row["task"], arm_of(row))] = {"both": len(a & b), "either": len(a | b)}
    return out


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def arm_table(runs, broken, tasks):
    rows = []
    for arm in ARMS:
        own = [runs[(t, arm)] for t in tasks if (t, arm) in runs]
        read = [broken[(t, arm)] for t in tasks if (t, arm) in broken]
        rows.append({"arm": arm, "versions": len(own), "second_turns": sum(r["second_turn"] for r in own),
                     "valid": mean([1.0 if is_valid(r) else 0.0 for r in own]), "tests_ok": mean([r["tests_ok"] for r in own]),
                     "typecheck_ok": mean([r["typecheck_ok"] for r in own]), "confirmed_violations": sum(v["both"] for v in read),
                     "either_violations": sum(v["either"] for v in read), "rule_readings": len(read),
                     "score": mean([r["score"] for r in own]), "added_lines": mean([r["added_lines"] for r in own]),
                     "deleted_lines": mean([r["deleted_lines"] for r in own]), "cost_usd": mean([r["cost_usd"] for r in own]),
                     "seconds": mean([r["seconds"] for r in own]), "tests_edited": sum(1 for r in own if r.get("tests_edited") == 1),
                     "ended_blocked": sum(1 for r in own if r.get("ended_blocked") == 1)})
    return rows


def unblocked(rows, runs, x, y):
    """The pairs neither of whose versions comes from a second turn that stopped at a denied tool call (Amendment 1)."""
    return [r for r in rows if not any(runs.get((r["task"], arm), {}).get("ended_blocked") == 1 for arm in (x, y))]


def labeller_agreement(rows):
    """Share of pairs where the two labellers give the same answer (an arm or same), and kappa."""
    if not rows:
        return None
    same = sum(r["claude"] == r["aside"] for r in rows) / len(rows)
    a, b = Counter(r["claude"] for r in rows), Counter(r["aside"] for r in rows)
    chance = sum(a[k] * b[k] for k in a) / len(rows) ** 2
    return {"pairs": len(rows), "same_answer": same, "kappa": (same - chance) / (1 - chance) if chance < 1 else None}


def analyze():
    repo_of = {row["task"]: row["repo"] for row in read_csv("r5-tasks.csv")}
    runs, broken = arm_runs(), violations()
    results = outcomes(read_csv("r6-pair-items.csv"), answers(read_csv("r6-pair-claude.csv")), answers(read_csv("r6-pair-aside.csv")), repo_of)
    comparisons = {}
    for name, (x, y) in COMPARISONS.items():
        rows = [r for r in results if r["comparison"] == name]
        both = sorted(t for t in repo_of if (t, x) in runs and (t, y) in runs)
        label, facts = verdict(rows, x, y, valid_shares(runs, both))
        clear = unblocked(rows, runs, x, y)
        comparisons[name] = {"first": x, "second": y, "verdict": label, **facts,
                             "unblocked": {"pairs": len(clear), "decided": sum(r["result"] not in ("same", "split") for r in clear),
                                           "wins": sum(r["result"] == x for r in clear), "share": win_share(clear, x)},
                             "by_repo": {repo: Counter(r["result"] for r in rows if r["repo"] == repo) for repo in sorted(set(repo_of.values()))},
                             "agreement": labeller_agreement(rows)}
    pr_rule = read_csv("r6-pr-rule.csv")
    calls = read_csv("r6-label-calls.csv")
    return {"verdict": comparisons["FR"]["verdict"], "comparisons": comparisons, "arms": arm_table(runs, broken, sorted(repo_of)),
            "tasks": len(repo_of), "second_turn_runs": len(read_csv("r6-runs.csv")),
            "run_status": dict(Counter(row["status"] for row in read_csv("r6-runs.csv"))),
            "pr_rule": {c: {"tasks": sum(r["condition"] == c for r in pr_rule), "prompt": sum(r["condition"] == c and r["prompt"] == "1" for r in pr_rule)}
                        for c in ("without", "with")},
            "labelling": {"calls": len(calls), "failed": sum(c["status"] != "ok" for c in calls),
                          "cost_usd": sum(number(c["cost_usd"]) or 0.0 for c in calls), "seconds": sum(number(c["seconds"]) or 0.0 for c in calls)}}


def pct(value):
    return "n/a" if value is None else f"{100 * value:.1f}%"


def num(value, digits=1):
    return "n/a" if value is None else f"{value:.{digits}f}"


NAMES = {"FR": "F against R (feedback against rules): the experiment's verdict", "FS": "F against S (the product's feedback against a generic second pass)",
         "RFR": "RF against R (feedback added to rules)", "RN": "R against N (rules against no rules, R5 read with this measure; reference)"}


def report(r):
    lines = ["# R6 results: written rules against feedback after the fact", "",
             f"Tasks {r['tasks']}, second-turn runs {r['second_turn_runs']} ({r['run_status']}).", "",
             f"**Verdict (F against R): {r['verdict']}**", ""]
    for name, c in r["comparisons"].items():
        x, y = c["first"], c["second"]
        lines += [f"## {NAMES[name]}", "",
                  f"- Verdict: **{c['verdict']}**.",
                  f"- Readable pairs {c['pairs']}: both labellers pick {x} in {c['wins']}, {y} in {c['losses']}, both say same in {c['same']}, they differ in {c['split']}.",
                  f"- {x} wins {pct(c['share'])} of the {c['decided']} decided pairs (95% interval {pct(c['low'])} to {pct(c['high'])}; with one repository left out {pct(c['leave_one_out_low'])} to {pct(c['leave_one_out_high'])}).",
                  f"- Valid versions (tests and type check pass): {x} {pct(c['valid_first'])}, {y} {pct(c['valid_second'])}.",
                  f"- Without pairs where a second turn stopped at a denied tool call (secondary): {c['unblocked']['pairs']} pairs, {x} wins {c['unblocked']['wins']} of {c['unblocked']['decided']} decided ({pct(c['unblocked']['share'])}).",
                  "- Labellers give the same answer on " + (f"{pct(c['agreement']['same_answer'])} of pairs (kappa {num(c['agreement']['kappa'], 2)})." if c["agreement"] else "n/a."),
                  ""]
    lines += ["## Arms (secondary, no verdict)", "",
              "| arm | versions | second turns | valid | confirmed violations | either labeller | MergeGrade score | added lines | deleted lines | list price (US$) | seconds |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in r["arms"]:
        lines.append(f"| {a['arm']} | {a['versions']} | {a['second_turns']} | {pct(a['valid'])} | {a['confirmed_violations']} | {a['either_violations']} | "
                     f"{num(a['score'])} | {num(a['added_lines'])} | {num(a['deleted_lines'])} | {num(a['cost_usd'], 3)} | {num(a['seconds'], 0)} |")
    pr, lab = r["pr_rule"], r["labelling"]
    lines += ["", "Cost and time of F, S and RF include the first run. Score: mean research score of the target files.", "",
              f"- The product's pull-request rule would have written a prompt for {pr['without']['prompt']} of {pr['without']['tasks']} first runs without the rules and {pr['with']['prompt']} of {pr['with']['tasks']} with them.",
              f"- Versions whose second turn edited a test file (restored before the tests ran): " + ", ".join(f"{a['arm']} {a['tests_edited']}" for a in r["arms"] if a["arm"] in ("F", "S", "RF")) + ".",
              "- Second turns that stopped at a denied tool call (Amendment 1): " + ", ".join(f"{a['arm']} {a['ended_blocked']}" for a in r["arms"] if a["arm"] in ("F", "S", "RF")) + ".",
              f"- Labelling: {lab['calls']} calls, {lab['failed']} failed, {num(lab['seconds'] / 60)} minutes, Claude Code list price US${num(lab['cost_usd'], 2)} (Aside's is not reported by its CLI).", ""]
    return "\n".join(lines)


def main():
    result = analyze()
    (HERE / "results-r6.json").write_text(json.dumps(result, indent=1))
    text = report(result)
    (HERE / "results-r6.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
