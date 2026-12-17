"""S3 stage 1, analysis (PREREGISTRATION-S3.md): do MergeGrade's numbers, and three candidate checks,
point the same way as the maintainers' own decision to merge or close an agent's pull request?

Reads s3-prs.csv (one row per sampled PR, graded as first opened), s3-planted.csv, s3-items.csv and
s3-read-<reader>.csv. Writes results-s3.md and results-s3.json.

  python3 s3_analyze.py

A pair is one merged and one closed-unmerged PR of the same repository. A signal "agrees" in a pair
when it is better on the merged PR, is "against" when it is better on the closed one, and "ties"
when equal. Intervals resample repositories, not pairs, because the pairs of a repository share PRs.
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261217
ROUNDS = 5000
WIN, FLOOR = 0.60, 0.50            # decided share needed, and what its lower bound must clear
SIZE_RATIO = 2.0                   # a pair is size-matched when its changed lines are within this factor
SIZE_WIN = 0.55                    # decided share a flag must keep among size-matched pairs
NEED = {"graded": 100, "flag": 40}  # decided pairs below which a signal gets no verdict
NEED_MATCHED = 20                  # decided size-matched pairs below which the size control is not readable
PLANT_RECALL, PLANT_FALSE, PLANT_CASES = 0.80, 0.10, 25
READ_PASS, READ_ITEMS = 0.80, 10
READERS = ("aside", "codex")
SIZE = "lines"
PRIMARY = "score"
# name: (column of s3-prs.csv, +1 when higher favours a merge and -1 when lower does, kind, family)
SIGNALS = {
    "lines": ("lines", -1, "graded", "baseline"),
    "files": ("files", -1, "graded", "baseline"),
    "tests": ("tests", +1, "flag", "baseline"),
    "score": ("score", +1, "graded", "product"),
    "gate": ("gate", +1, "flag", "product"),
    "min_delta": ("min_delta", +1, "graded", "product"),
    "size_warning": ("size_warning", -1, "flag", "product"),
    "unfinished": ("unfinished", -1, "flag", "candidate"),
    "mixed": ("mixed", -1, "flag", "candidate"),
}
CHECK_RULES = {"unfinished": ("U1", "U2"), "mixed": ("M",)}
ZERO = (0, 0, 0)


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


# --- pairs ---------------------------------------------------------------------------------------

def repo_pairs(rows):
    """{repo: [(merged row, closed row), ...]} over the rows that were graded."""
    sides = {}
    for row in rows:
        if row.get("status") == "ok":
            sides.setdefault(row["repo"], {"1": [], "0": []})[row["merged"]].append(row)
    pairs = {repo: [(m, c) for m in side["1"] for c in side["0"]] for repo, side in sides.items()}
    return {repo: found for repo, found in sorted(pairs.items()) if found}


def outcome(pair, signal):
    """0 agrees, 1 against, 2 tie; None when either PR has no value for the signal."""
    column, direction = SIGNALS[signal][:2]
    merged, closed = (number(row.get(column)) for row in pair)
    if merged is None or closed is None:
        return None
    gap = (merged - closed) * direction
    return 0 if gap > 0 else 1 if gap < 0 else 2


def size_matched(pair):
    lines = [number(row.get("lines")) for row in pair]
    if None in lines:
        return False
    return max(lines) <= SIZE_RATIO * max(1.0, min(lines))


def add(tally, kind):
    return tuple(count + (index == kind) for index, count in enumerate(tally))


def unit(pairs, signal):
    """One repository's counts for a signal: its own tally, the tally of changed lines over the
    same pairs, and its own tally over the size-matched pairs. Each is (agree, against, ties)."""
    own, size, matched = ZERO, ZERO, ZERO
    for pair in pairs:
        kind = outcome(pair, signal)
        if kind is None:
            continue
        own, size = add(own, kind), add(size, outcome(pair, SIZE))
        if size_matched(pair):
            matched = add(matched, kind)
    return {"own": own, "size": size, "matched": matched}


def total(units, part):
    return tuple(sum(column) for column in zip(*(u[part] for u in units))) if units else ZERO


def share(tally):
    """Decided share: of the pairs where the signal differs, how many favour the merged PR."""
    decided = tally[0] + tally[1]
    return tally[0] / decided if decided else None


def auc(tally):
    """Share of all pairs favouring the merged PR, a tie counting half."""
    pairs = sum(tally)
    return (tally[0] + 0.5 * tally[2]) / pairs if pairs else None


def over_size(units):
    """The signal's all-pairs share minus that of changed lines, over the same pairs."""
    own, size = auc(total(units, "own")), auc(total(units, "size"))
    return None if own is None or size is None else own - size


def interval(units, statistic, seed=SEED, rounds=ROUNDS):
    """Percentile interval (2.5, 97.5) of `statistic` over resamples of the repositories."""
    rnd = random.Random(seed)
    draws = [statistic([rnd.choice(units) for _ in units]) for _ in range(rounds)] if units else []
    values = sorted(value for value in draws if value is not None)
    if not values:
        return (None, None)
    at = lambda q: values[min(len(values) - 1, max(0, round(q * (len(values) - 1))))]
    return (at(0.025), at(0.975))


# --- verdicts ------------------------------------------------------------------------------------

def measure(pairs_by_repo, signal):
    units = [unit(pairs, signal) for pairs in pairs_by_repo.values()]
    units = [u for u in units if sum(u["own"])]
    own, matched = total(units, "own"), total(units, "matched")
    result = {"signal": signal, "kind": SIGNALS[signal][2], "family": SIGNALS[signal][3], "repos": len(units), "pairs": sum(own),
              "agree": own[0], "against": own[1], "ties": own[2], "decided": own[0] + own[1], "share": share(own), "auc": auc(own),
              "share_interval": interval(units, lambda drawn: share(total(drawn, "own"))),
              "over_size": over_size(units), "over_size_interval": interval(units, over_size),
              "matched_decided": matched[0] + matched[1], "matched_share": share(matched)}
    result["verdict"] = verdict(result)
    return result


def verdict(m):
    if m["decided"] < NEED[m["kind"]]:
        return "no verdict"
    low = m["share_interval"][0]
    if m["share"] < WIN or low is None or low <= FLOOR:
        return "not shown"
    if m["signal"] == SIZE:
        return "separates"
    if m["kind"] == "graded":
        low = m["over_size_interval"][0]
        beyond = low is not None and low > 0
    elif m["matched_decided"] < NEED_MATCHED:
        return "separates, size control not readable"
    else:
        beyond = m["matched_share"] >= SIZE_WIN
    return "separates beyond size" if beyond else "separates, not beyond size"


def planted(rows):
    """Stage B, the planted cases of the unfinished-change check."""
    ok = [row for row in rows if row.get("status", "ok") == "ok"]
    count = lambda kind: [row["flagged"] == "1" for row in ok if row["kind"] == kind]
    positive, negative = count("positive"), count("negative")
    recall = sum(positive) / len(positive) if positive else None
    false = sum(negative) / len(negative) if negative else None
    if len(positive) < PLANT_CASES or len(negative) < PLANT_CASES:
        result = "no verdict"
    else:
        result = "pass" if recall >= PLANT_RECALL and false <= PLANT_FALSE else "fail"
    return {"positive": len(positive), "found": sum(positive), "recall": recall, "negative": len(negative), "false_flags": sum(negative), "false_rate": false, "verdict": result}


def reading(items, answers):
    """Stage B, the reading of flagged items: `answers` is {reader: {item: answer}}."""
    out = {}
    for check, rules in CHECK_RULES.items():
        drawn = [row["item"] for row in items if row["rule"] in rules and row.get("drawn") == "1"]
        both = [item for item in drawn if all(item in answers.get(reader, {}) for reader in READERS)]
        real = sum(all(answers[reader][item] == "yes" for reader in READERS) for item in both)
        each = {reader: sum(answers[reader][item] == "yes" for item in both) for reader in READERS}
        rate = real / len(both) if both else None
        result = "no verdict" if len(both) < READ_ITEMS else "pass" if rate >= READ_PASS else "fail"
        out[check] = {"drawn": len(drawn), "read_by_both": len(both), "both_yes": real, "yes_by_reader": each, "precision": rate, "verdict": result}
    return out


def stage_b(plant, read):
    """A check passes B when its reading passes and, for the unfinished-change check, the planted cases too."""
    parts = {"unfinished": (plant["verdict"], read["unfinished"]["verdict"]), "mixed": (read["mixed"]["verdict"],)}
    return {check: "pass" if all(p == "pass" for p in found) else "fail" if "fail" in found else "no verdict" for check, found in parts.items()}


def actions(measures, passed_b):
    """The lines of the preregistered table that apply."""
    by = {m["signal"]: m["verdict"] for m in measures}
    product = [s for s, spec in SIGNALS.items() if spec[3] == "product"]
    beyond = [s for s in product if by[s] == "separates beyond size"]
    lines = []
    if PRIMARY in beyond:
        lines.append("PR score separates beyond size: 'triage before review' has support in this sample (any public use is the owner's decision).")
    elif beyond:
        lines.append(f"PR score does not separate beyond size; {', '.join(beyond)} does: no claim from the score, and the other signal is a lead to confirm on a new sample.")
    elif any(by[s].startswith("separates") for s in [*product, SIZE, "files"]):
        lines.append("Only size separates, or the product's signals do not hold beyond size: do not say the score triages pull requests; lead the first screen with size and scope.")
    elif all(by[s] == "not shown" for s in [*product, SIZE, "files"]):
        lines.append("Nothing separates, changed lines included: redesign with another outcome before any further claim.")
    else:
        lines.append("No line of the table applies cleanly (some signals have no verdict): reported as it is.")
    for check in CHECK_RULES:
        won = by[check] == "separates beyond size" and passed_b[check] == "pass"
        lines.append(f"{check}: " + ("passes A and B: mock-up first, then build it, then stage C." if won else f"not built (A: {by[check]}; B: {passed_b[check]})."))
    return lines


# --- report --------------------------------------------------------------------------------------

def pct(value):
    return "" if value is None else f"{100 * value:.1f}"


def span(pair, points=False):
    if pair[0] is None:
        return ""
    return f"{100 * pair[0]:+.1f} to {100 * pair[1]:+.1f}" if points else f"{100 * pair[0]:.1f} to {100 * pair[1]:.1f}"


def table(measures):
    head = ["signal", "family", "repos", "pairs", "agree", "against", "ties", "decided share %", "95% interval", "all-pairs %", "minus changed lines (points)", "its interval", "size-matched: decided", "share %", "verdict"]
    rows = [[m["signal"], m["family"], m["repos"], m["pairs"], m["agree"], m["against"], m["ties"], pct(m["share"]), span(m["share_interval"]), pct(m["auc"]),
             "" if m["over_size"] is None else f"{100 * m['over_size']:+.1f}", span(m["over_size_interval"], True), m["matched_decided"], pct(m["matched_share"]), m["verdict"]] for m in measures]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows])


def subset(rows, keep):
    return [measure(repo_pairs([row for row in rows if keep(row)]), PRIMARY)]


def analyse(prs, plant_rows, items, answers):
    test = [row for row in prs if row["role"] == "test"]
    dev = [row for row in prs if row["role"] == "dev"]
    pairs = repo_pairs(test)
    measures = [measure(pairs, signal) for signal in SIGNALS]
    plant, read = planted(plant_rows), reading(items, answers)
    passed = stage_b(plant, read)
    agents = sorted({row["agent"] for row in test if row.get("agent")})
    merged = [row for row in test if row.get("status") == "ok" and row["merged"] == "1"]
    return {"counts": {"rows": len(prs), "test_status": dict(Counter(row["status"] for row in test)), "dev_status": dict(Counter(row["status"] for row in dev)),
                       "test_repos_with_pairs": len(pairs), "head_rule": dict(Counter(row.get("head_rule", "") for row in test if row.get("status") == "ok")),
                       "merged_with_later_commits": sum((number(row.get("review_commits")) or 0) > 0 for row in merged), "merged": len(merged)},
            "test": measures, "dev": [measure(repo_pairs(dev), signal) for signal in SIGNALS],
            "beside": {"score, PRs whose first-opened commit is known": subset(test, lambda row: row.get("head_rule") != "first_source_commit"),
                       **{f"score, agent {agent}": subset(test, lambda row, agent=agent: row.get("agent") == agent) for agent in agents}},
            "planted": plant, "reading": read, "stage_b": passed, "actions": actions(measures, passed)}


def report(result):
    c, p = result["counts"], result["planted"]
    out = ["# S3 stage 1: results", "", "Written by `s3_analyze.py`. Rules: `PREREGISTRATION-S3.md`.", "",
           f"Rows {c['rows']}. Test repositories: status {c['test_status']}, {c['test_repos_with_pairs']} repositories with at least one pair. Dev repositories: status {c['dev_status']}.",
           f"Which commit was graded (test, graded rows): {c['head_rule']}. Merged PRs with commits after the graded one: {c['merged_with_later_commits']} of {c['merged']}.", "",
           "## A. Test repositories (the verdicts)", "", table(result["test"]), "",
           "## Beside: PR score in parts of the test sample (no verdict is read from these)", ""]
    for name, measures in result["beside"].items():
        out += [f"**{name}**", "", table(measures), ""]
    out += ["## Dev repositories (the checks were tuned here; no verdict is read from these)", "", table(result["dev"]), "", "## B. The candidate checks themselves", "",
            f"Planted cases of the unfinished-change check: found {p['found']} of {p['positive']} ({pct(p['recall'])}%), flagged {p['false_flags']} of {p['negative']} complete changes ({pct(p['false_rate'])}%): **{p['verdict']}**.", ""]
    for check, r in result["reading"].items():
        out.append(f"Reading, {check}: {r['both_yes']} of {r['read_by_both']} items real by both readers ({pct(r['precision'])}%; by reader {r['yes_by_reader']}; drawn {r['drawn']}): **{r['verdict']}**.")
    out += ["", "Stage B by check: " + ", ".join(f"{check} **{found}**" for check, found in result["stage_b"].items()) + ".", "", "## What the preregistered table says", ""]
    return "\n".join(out + [f"- {line}" for line in result["actions"]]) + "\n"


def main():
    answers = {reader: {row["item"]: row["answer"] for row in read_csv(f"s3-read-{reader}.csv")} for reader in READERS}
    result = analyse(read_csv("s3-prs.csv"), read_csv("s3-planted.csv"), read_csv("s3-items.csv"), answers)
    (HERE / "results-s3.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-s3.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
