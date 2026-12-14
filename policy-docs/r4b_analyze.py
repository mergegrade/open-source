"""R4b analysis: do violations of a written rule fall after the rule enters a document.

Reads r4b-rules.csv, r4b-events.csv, r4b-counts.csv, r4b-mentions.csv and r4b-patterns.csv.
Writes results-r4b.md and results-r4b.json. Verdict rules: PREREGISTRATION-R3B-R4B.md.
"""
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
SEED = 20261214
MIN_LINES, MIN_MATCHES, MIN_REPOS, MIN_DESCRIPTIVE = 500, 5, 20, 8
WHO = ("human", "agent")


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def load_counts():
    counts = defaultdict(Counter)
    for row in read_csv("r4b-counts.csv"):
        counts[row["repo"]][(row["window"], row["who"], row["key"])] += int(row["value"])
    return counts


def total(counts, window, key, who=WHO):
    return sum(counts[(window, w, key)] for w in who)


def exposure(counts, window, pattern, who=WHO):
    return sum(total(counts, window, f"lines:{language}", who) for language in pattern["languages"].split("+"))


def side(counts, patterns, who=WHO):
    """Matches and exposure of a set of patterns, before and after."""
    out = {}
    for window in ("before", "after"):
        out[window] = (sum(total(counts, window, f"match:{p['pattern']}", who) for p in patterns),
                       sum(exposure(counts, window, p, who) for p in patterns))
    return out


def log_ratio(part):
    (before, lines_before), (after, lines_after) = part["before"], part["after"]
    return math.log((after + 0.5) / lines_after) - math.log((before + 0.5) / lines_before)


def rate(matches, lines):
    return 1000 * matches / lines if lines else 0.0


def repo_row(repo, event_rules, rules, patterns, mentioned, counts):
    """One repository's treated and control counts and whether it enters the primary analysis."""
    by_name = {p["pattern"]: p for p in patterns}
    treated_names = sorted({rules[r]["pattern"] for r in event_rules if rules[r]["pattern"]})
    all_mapped = {r["pattern"] for r in rules.values() if r["repo"] == repo and r["pattern"]}
    treated = [by_name[name] for name in treated_names]
    languages = {lang for p in treated for lang in p["languages"].split("+")}
    control = [p for p in patterns if p["scope"] == "generic" and p["pattern"] not in all_mapped
               and not mentioned.get((repo, p["pattern"]), 1) and set(p["languages"].split("+")) & languages]
    t, c = side(counts, treated), side(counts, control)
    scope_lines = {w: sum(total(counts, w, f"lines:{lang}") for lang in languages) for w in ("before", "after")}
    row = {"repo": repo, "treated_patterns": treated_names, "control_patterns": len(control),
           "treated": t, "control": c, "lines": scope_lines, "reason": ""}
    if not treated:
        row["reason"] = "file-length rule only"
    elif min(scope_lines.values()) < MIN_LINES:
        row["reason"] = "under 500 added lines in a window"
    elif t["before"][0] + t["after"][0] < MIN_MATCHES:
        row["reason"] = "treated patterns matched under 5 times"
    elif c["before"][0] + c["after"][0] < MIN_MATCHES or min(c["before"][1], c["after"][1]) == 0:
        row["reason"] = "control patterns matched under 5 times"
    if not row["reason"]:
        row["log_treated"], row["log_control"] = log_ratio(t), log_ratio(c)
        row["did"] = row["log_treated"] - row["log_control"]
    row["agent_after"] = side(counts, treated, ("agent",))["after"] if treated else (0, 0)
    row["human_after"] = side(counts, treated, ("human",))["after"] if treated else (0, 0)
    return row


def bootstrap(values, seed=SEED, rounds=2000):
    rnd = random.Random(seed)
    means = sorted(mean(rnd.choices(values, k=len(values))) for _ in range(rounds))
    return means[int(0.025 * rounds)], means[int(0.975 * rounds) - 1]


def estimate(values):
    if not values:
        return None
    low, high = bootstrap(values) if len(values) > 1 else (values[0], values[0])
    return {"n": len(values), "ratio": math.exp(mean(values)), "low": math.exp(low), "high": math.exp(high)}


def file_length(events, rules, counts):
    rows = []
    for event in events:
        limits = [rules[r]["file_length_limit"] for r in event["rules"].split() if rules[r]["file_length_limit"]]
        if event["status"] == "ok" and limits:
            c = counts[event["repo"]]
            rows.append({"repo": event["repo"], "limit": min(map(int, limits)),
                         **{f"{w}_{k}": total(c, w, k) for w in ("before", "after") for k in ("new_files", "new_files_over")}})
    return rows


def analyze():
    rules = {r["rule"]: r for r in read_csv("r4b-rules.csv")}
    patterns = read_csv("r4b-patterns.csv")
    mentioned = {(m["repo"], m["pattern"]): int(m["mentioned"]) for m in read_csv("r4b-mentions.csv")}
    events, counts = read_csv("r4b-events.csv"), load_counts()
    dates = read_csv("r4b-dates.csv")
    rows = [repo_row(e["repo"], e["rules"].split(), rules, patterns, mentioned, counts[e["repo"]])
            for e in events if e["status"] == "ok"]
    entered = [r for r in rows if not r["reason"]]
    with_rule = [r for r in rows if r["treated_patterns"] and r["lines"]["after"] >= MIN_LINES]
    still = [r for r in with_rule if r["treated"]["after"][0] > 0]
    primary = estimate([r["did"] for r in entered])
    pooled = {who: [sum(r[f"{who}_after"][i] for r in with_rule) for i in (0, 1)] for who in WHO}
    return {
        "rules_mapped": sum(1 for r in rules.values() if r["pattern"]),
        "rules_dated": sum(1 for d in dates if d["date"] and not d["note"]),
        "date_notes": dict(Counter(d["note"] or "dated" for d in dates)),
        "events": dict(Counter(e["status"] for e in events)),
        "excluded": dict(Counter(r["reason"] for r in rows if r["reason"])),
        "entered": len(entered),
        "primary": primary,
        "treated_only": estimate([r["log_treated"] for r in entered]),
        "control_only": estimate([r["log_control"] for r in entered]),
        "followed": bool(primary and len(entered) >= MIN_REPOS and primary["ratio"] <= 0.70 and primary["high"] < 1),
        "still_violating": {"repositories": len(with_rule), "with_violation": len(still),
                            "median_rate_per_1000": median([rate(*r["treated"]["after"]) for r in with_rule]) if with_rule else 0.0},
        "zero_before": sum(1 for r in with_rule if r["treated"]["before"][0] == 0),
        "after_by_author": {who: {"matches": pooled[who][0], "lines": pooled[who][1], "rate": rate(*pooled[who])} for who in WHO},
        "file_length": file_length(events, rules, counts),
        "repositories": rows,
    }


def verdict_line(r):
    if r["entered"] < MIN_REPOS:
        return (f"**Verdict: none.** {r['entered']} repositories enter the comparison; the preregistration needs "
                f"{MIN_REPOS}. {'The estimate below is descriptive.' if r['entered'] >= MIN_DESCRIPTIVE else 'Only counts are shown.'}")
    return f"**Verdict:** written rules are {'followed' if r['followed'] else 'not shown to be followed'} (bar: ratio of ratios 0.70 or lower, upper end below 1)."


def ratio_text(e):
    return f"{e['ratio']:.2f} ({e['low']:.2f} to {e['high']:.2f}), {e['n']} repositories" if e else "none"


def report(r):
    s = r["still_violating"]
    out = ["# R4b results: after a rule is written into a document, does new code follow it", "",
           f"Rules mapped to a line pattern: {r['rules_mapped']}; dated since 2025: {r['rules_dated']} "
           f"({', '.join(f'{k} {v}' for k, v in r['date_notes'].items())}). Repositories with an event day: "
           f"{', '.join(f'{k} {v}' for k, v in r['events'].items())}. Left out of the comparison: "
           f"{', '.join(f'{k} {v}' for k, v in r['excluded'].items()) or 'none'}.", "", verdict_line(r), ""]
    if r["entered"] >= MIN_DESCRIPTIVE:
        out += ["| after / before, per 1,000 added lines | ratio (bootstrap 95%) |", "|---|---|",
                f"| treated patterns beyond control (ratio of ratios) | {ratio_text(r['primary'])} |",
                f"| treated patterns alone | {ratio_text(r['treated_only'])} |",
                f"| control patterns alone | {ratio_text(r['control_only'])} |", ""]
    out += [f"- Of {s['repositories']} repositories with 500 or more added lines after their rule, {s['with_violation']} still add lines "
            f"that match their own rule's pattern; median {s['median_rate_per_1000']:.2f} per 1,000 added lines. "
            f"{r['zero_before']} had no match before the rule either.",
            "- After window, by author: " + "; ".join(
                f"{who} {v['matches']} matches in {v['lines']} lines ({v['rate']:.2f} per 1,000)" for who, v in r["after_by_author"].items()) + ".",
            "", "## Repositories", "",
            "| repository | treated patterns | treated before | treated after | control before | control after | note |", "|---|---|---|---|---|---|---|"]
    for row in r["repositories"]:
        t, c = row["treated"], row["control"]
        out.append(f"| {row['repo']} | {', '.join(row['treated_patterns']) or 'none'} | {t['before'][0]} / {t['before'][1]} | {t['after'][0]} / {t['after'][1]} "
                   f"| {c['before'][0]} / {c['before'][1]} | {c['after'][0]} / {c['after'][1]} | {row['reason']} |")
    out += ["", "Cells are matches / added lines in the pattern's files."]
    if r["file_length"]:
        out += ["", "## File-length rules (not part of the verdict)", "", "| repository | limit | new files before (over) | new files after (over) |", "|---|---|---|---|"]
        out += [f"| {f['repo']} | {f['limit']} | {f['before_new_files']} ({f['before_new_files_over']}) | {f['after_new_files']} ({f['after_new_files_over']}) |"
                for f in r["file_length"]]
    return "\n".join(out) + "\n"


def main():
    result = analyze()
    (HERE / "results-r4b.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-r4b.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
