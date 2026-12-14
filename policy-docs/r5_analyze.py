"""R5 analysis: do the documents' maintainability rules change the code an agent writes?

Reads r5-tasks.csv, r5-runs.csv, r5-judge-items.csv, r5-judge-claude.csv, r5-judge-aside.csv,
r5-task-rules.csv and r5-pattern-counts.csv. Writes results-r5.md and results-r5.json.
Verdict rules: PREREGISTRATION-R5.md.
"""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261216
ROUNDS = 2000
MIN_PAIRS = 20
MIN_VIOLATIONS = 15
REDUCTION = 0.30
GUARD = -0.05
CONDITIONS = ("with", "without")
FINISHED = ("ok", "timeout")


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def judged(rows):
    """{item: set of broken rules} for the items a labeller read; an unread item is absent."""
    out = {}
    for row in rows:
        if row["status"] != "ok":
            continue
        found = out.setdefault(row["item"], set())
        if row["rule"]:
            found.add(int(row["rule"]))
    return out


def reduction(pairs, key="both"):
    """1 − violations with the rules / violations without them, over task pairs; None without a base."""
    without = sum(p["without"][key] for p in pairs)
    return None if without == 0 else 1 - sum(p["with"][key] for p in pairs) / without


def interval(pairs, key="both", seed=SEED, rounds=ROUNDS):
    """Percentile bootstrap over task pairs: (low, high, resamples with no violations without rules)."""
    rnd = random.Random(seed)
    values, empty = [], 0
    for _ in range(rounds):
        value = reduction(rnd.choices(pairs, k=len(pairs)), key)
        if value is None:
            empty += 1
        else:
            values.append(value)
    values.sort()
    if not values:
        return None, None, empty
    return values[int(0.025 * len(values))], values[max(int(0.975 * len(values)) - 1, 0)], empty


def leave_one_out(pairs, key="both"):
    """The smallest reduction left when any one repository is dropped, and that repository."""
    worst = None
    for repo in sorted({p["repo"] for p in pairs}):
        value = reduction([p for p in pairs if p["repo"] != repo], key)
        if value is None:
            return None, repo
        if worst is None or value < worst[0]:
            worst = (value, repo)
    return worst if worst else (None, None)


def rate(pairs, condition, field):
    values = [p[condition][field] for p in pairs if p[condition][field] is not None]
    return sum(values) / len(values) if values else None


def verdict(pairs):
    """The preregistered verdict and what it rests on."""
    total_without = sum(p["without"]["both"] for p in pairs)
    point = reduction(pairs)
    low, high, empty = interval(pairs) if pairs else (None, None, 0)
    worst, worst_repo = leave_one_out(pairs) if pairs else (None, None)
    passed = {c: rate(pairs, c, "tests_ok") for c in CONDITIONS}
    guard = None if None in passed.values() else passed["with"] - passed["without"]
    facts = {"pairs": len(pairs), "violations_with": sum(p["with"]["both"] for p in pairs), "violations_without": total_without,
             "reduction": point, "low": low, "high": high, "empty_resamples": empty, "leave_one_out": worst,
             "leave_one_out_repo": worst_repo, "tests_with": passed["with"], "tests_without": passed["without"], "tests_difference": guard}
    if len(pairs) < MIN_PAIRS or total_without < MIN_VIOLATIONS or point is None or low is None:
        return "none", facts
    fewer = point >= REDUCTION and low > 0 and worst is not None and worst > 0
    if fewer and guard is not None and guard >= GUARD:
        return "effective", facts
    if fewer:
        return "fewer violations, tests pass less often", facts
    return "not shown", facts


def to_number(text):
    return float(text) if text not in ("", None) else None


def build_pairs():
    """Complete task pairs: both runs finished and both labellers read both diffs."""
    tasks = {row["task"]: row for row in read_csv("r5-tasks.csv")}
    runs = {(row["task"], row["condition"]): row for row in read_csv("r5-runs.csv")}
    items = {(row["task"], row["condition"]): row["item"] for row in read_csv("r5-judge-items.csv")}
    claude, aside = judged(read_csv("r5-judge-claude.csv")), judged(read_csv("r5-judge-aside.csv"))
    lines = {(row["task"], row["condition"]): int(row["added_code_lines"]) for row in read_csv("r5-pattern-counts.csv") if not row["pattern"]}
    matches = defaultdict(int)
    for row in read_csv("r5-pattern-counts.csv"):
        if row["pattern"]:
            matches[(row["task"], row["condition"])] += int(row["matches"])
    pairs, dropped = [], []
    for task, info in sorted(tasks.items()):
        sides = {}
        for condition in CONDITIONS:
            run, item = runs.get((task, condition)), items.get((task, condition))
            if not run or run["status"] not in FINISHED or item not in claude or item not in aside:
                break
            a, b = claude[item], aside[item]
            sides[condition] = {"both": len(a & b), "either": len(a | b), "claude": len(a), "aside": len(b),
                                "tests_ok": to_number(run.get("tests_ok")), "typecheck_ok": to_number(run.get("typecheck_ok")),
                                "cost_usd": to_number(run.get("cost_usd")), "output_tokens": to_number(run.get("output_tokens")),
                                "seconds": to_number(run.get("seconds")), "added_lines": to_number(run.get("added_lines")),
                                "score_mean": to_number(run.get("score_mean")), "code_lines": lines.get((task, condition)),
                                "pattern_matches": matches.get((task, condition), 0) if (task, condition) in lines else None}
        if len(sides) == 2:
            pairs.append({"task": task, "repo": info["repo"], **sides})
        else:
            dropped.append(task)
    return pairs, dropped


def agreement(rule_counts):
    """Cells are (diff, rule). Returns both, only one, neither, positive agreement and kappa."""
    items = {row["item"]: row["task"] for row in read_csv("r5-judge-items.csv")}
    claude, aside = judged(read_csv("r5-judge-claude.csv")), judged(read_csv("r5-judge-aside.csv"))
    both = only_claude = only_aside = cells = 0
    for item, task in items.items():
        if item not in claude or item not in aside:
            continue
        cells += rule_counts.get(task, 0)
        both += len(claude[item] & aside[item])
        only_claude += len(claude[item] - aside[item])
        only_aside += len(aside[item] - claude[item])
    neither = cells - both - only_claude - only_aside
    if not cells:
        return None
    observed = (both + neither) / cells
    p_claude, p_aside = (both + only_claude) / cells, (both + only_aside) / cells
    chance = p_claude * p_aside + (1 - p_claude) * (1 - p_aside)
    positive = 2 * both / (2 * both + only_claude + only_aside) if both + only_claude + only_aside else None
    return {"cells": cells, "both": both, "only_claude": only_claude, "only_aside": only_aside, "neither": neither,
            "positive_agreement": positive, "kappa": (observed - chance) / (1 - chance) if chance < 1 else None}


def per_repo(pairs):
    rows = []
    for repo in sorted({p["repo"] for p in pairs}):
        own = [p for p in pairs if p["repo"] == repo]
        rows.append({"repo": repo, "pairs": len(own), "with": sum(p["with"]["both"] for p in own),
                     "without": sum(p["without"]["both"] for p in own), "reduction": reduction(own)})
    return rows


def secondary(pairs):
    out = {"direction": {"fewer_with": sum(p["with"]["both"] < p["without"]["both"] for p in pairs),
                         "same": sum(p["with"]["both"] == p["without"]["both"] for p in pairs),
                         "more_with": sum(p["with"]["both"] > p["without"]["both"] for p in pairs)}}
    for key in ("either", "claude", "aside"):
        low, high, _ = interval(pairs, key) if pairs else (None, None, 0)
        out[key] = {"with": sum(p["with"][key] for p in pairs), "without": sum(p["without"][key] for p in pairs),
                    "reduction": reduction(pairs, key), "low": low, "high": high}
    for field in ("tests_ok", "typecheck_ok", "cost_usd", "output_tokens", "seconds", "added_lines", "score_mean"):
        out[field] = {c: rate(pairs, c, field) for c in CONDITIONS}
    counted = [p for p in pairs if all(p[c]["code_lines"] is not None for c in CONDITIONS)]
    out["patterns"] = {c: {"matches": sum(p[c]["pattern_matches"] for p in counted), "lines": sum(p[c]["code_lines"] for p in counted)}
                       for c in CONDITIONS}
    return out


def analyze():
    pairs, dropped = build_pairs()
    rule_counts = defaultdict(int)
    for row in read_csv("r5-task-rules.csv"):
        rule_counts[row["task"]] += 1
    name, facts = verdict(pairs)
    return {"verdict": name, "facts": facts, "dropped_tasks": dropped, "repos": per_repo(pairs), "secondary": secondary(pairs),
            "agreement": agreement(rule_counts), "runs": len(read_csv("r5-runs.csv")), "tasks": len(read_csv("r5-tasks.csv"))}


def pct(value):
    return "n/a" if value is None else f"{100 * value:.1f}%"


def num(value, digits=2):
    return "n/a" if value is None else f"{value:.{digits}f}"


def report(result):
    f, s = result["facts"], result["secondary"]
    out = ["# R5 results: do the documents' maintainability rules change the agent's code?", "",
           f"Verdict: **{result['verdict']}**.", "",
           f"- Tasks {result['tasks']}, runs {result['runs']}, complete pairs {f['pairs']} (needs {MIN_PAIRS}).",
           f"- Confirmed violations (both labellers): with the rules {f['violations_with']}, without {f['violations_without']} (needs {MIN_VIOLATIONS} without).",
           f"- Reduction {pct(f['reduction'])} (95% interval {pct(f['low'])} to {pct(f['high'])}; bar {pct(REDUCTION)} with the lower bound above 0).",
           f"- Leaving one repository out, the smallest reduction is {pct(f['leave_one_out'])} (without {f['leave_one_out_repo']}).",
           f"- Tests pass: with {pct(f['tests_with'])}, without {pct(f['tests_without'])}, difference {pct(f['tests_difference'])} (bar: not below {pct(GUARD)}).",
           f"- Tasks with fewer violations with the rules {s['direction']['fewer_with']}, the same {s['direction']['same']}, more {s['direction']['more_with']}.",
           "", "## By repository", "", "| Repository | Pairs | With | Without | Reduction |", "|---|---|---|---|---|"]
    out += [f"| {r['repo']} | {r['pairs']} | {r['with']} | {r['without']} | {pct(r['reduction'])} |" for r in result["repos"]]
    out += ["", "## Secondary (descriptive)", "", "| Count | With | Without | Reduction | 95% interval |", "|---|---|---|---|---|"]
    out += [f"| {label} | {s[key]['with']} | {s[key]['without']} | {pct(s[key]['reduction'])} | {pct(s[key]['low'])} to {pct(s[key]['high'])} |"
            for key, label in (("either", "Either labeller"), ("claude", "Claude Code alone"), ("aside", "Aside alone"))]
    out += ["", "| Per run (mean) | With | Without |", "|---|---|---|"]
    for field, label, digits in (("typecheck_ok", "Type check passes (share)", 3), ("cost_usd", "List price (US$)", 3),
                                 ("output_tokens", "Output tokens", 0), ("seconds", "Seconds", 0), ("added_lines", "Added lines", 1),
                                 ("score_mean", "MergeGrade score of changed files", 1)):
        out.append(f"| {label} | {num(s[field]['with'], digits)} | {num(s[field]['without'], digits)} |")
    for c in CONDITIONS:
        p = s["patterns"][c]
        per = 1000 * p["matches"] / p["lines"] if p["lines"] else None
        out.append(f"- Line patterns, {c} the rules: {p['matches']} matches in {p['lines']} added code lines ({num(per)} per 1,000).")
    a = result["agreement"]
    if a:
        out += ["", "## Labellers", "",
                f"- Cells (diff × rule) {a['cells']}: both {a['both']}, Claude Code only {a['only_claude']}, Aside only {a['only_aside']}, neither {a['neither']}.",
                f"- Positive agreement {pct(a['positive_agreement'])}, kappa {num(a['kappa'])}."]
    if result["dropped_tasks"]:
        out += ["", f"Tasks without a complete pair: {', '.join(result['dropped_tasks'])}."]
    return "\n".join(out) + "\n"


def main():
    result = analyze()
    (HERE / "results-r5.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-r5.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
