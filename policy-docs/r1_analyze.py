"""R1 analysis: shares of repositories with agent instruction files and policy documents.

Reads r1-repos.csv, r1-files.csv and, when present, r1-dates.csv; writes results-r1.md
and results-r1.json. The verdict rules are those of PREREGISTRATION-R1-R4A.md.
"""
import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
Z = 1.959964
AGENT_CLASSES = ["agents_md", "claude_md", "cursor", "copilot", "gemini", "windsurf", "cline_roo", "junie", "kiro"]
POLICY_CLASSES = ["contributing", "style_guide", "ai_policy", "pr_template"]
STAR_BANDS = [("2,000 to 4,999", 2000, 5000), ("5,000 to 19,999", 5000, 20000), ("20,000 and more", 20000, 10**9)]


def wilson(hits, total):
    """Wilson 95% score interval for a proportion."""
    if total == 0:
        return 0.0, 0.0
    share = hits / total
    denom = 1 + Z * Z / total
    centre = (share + Z * Z / (2 * total)) / denom
    half = Z * math.sqrt(share * (1 - share) / total + Z * Z / (4 * total * total)) / denom
    return centre - half, centre + half


def counts(row):
    """A matched file counts unless it was read and is blank, or is a symlink to nothing."""
    if row["nonblank_lines"] != "":
        return int(row["nonblank_lines"]) > 0
    return row["symlink_target"] == ""


def load():
    repos = [r for r in csv.DictReader((HERE / "r1-repos.csv").open()) if r["in_sample"] == "1"]
    files = [f for f in csv.DictReader((HERE / "r1-files.csv").open()) if counts(f)]
    return repos, files


def share_line(label, hits, total):
    low, high = wilson(hits, total)
    pct = 100 * hits / total if total else 0.0
    return {"label": label, "hits": hits, "total": total, "share": pct, "low": 100 * low, "high": 100 * high}


def repo_sets(files):
    """Map (kind, class, scope) and coarser keys to the set of repositories that have one."""
    sets = defaultdict(set)
    for f in files:
        repo = f["repo"]
        sets[(f["kind"], f["class"], f["scope"])].add(repo)
        sets[(f["kind"], f["class"], "any")].add(repo)
        sets[(f["kind"], "any", f["scope"])].add(repo)
        sets[(f["kind"], "any", "any")].add(repo)
        if f["kind"] == "policy" and f["class"] != "pr_template" and f["scope"] == "root":
            sets[("policy", "no_template", "root")].add(repo)
    return sets


def strata(repos, with_agent):
    by_language, by_stars = [], []
    for language in ("TypeScript", "JavaScript", "Python"):
        group = [r["repo"] for r in repos if r["language"] == language]
        by_language.append(share_line(language, len(with_agent & set(group)), len(group)))
    for label, low, high in STAR_BANDS:
        group = [r["repo"] for r in repos if low <= int(r["stars"]) < high]
        by_stars.append(share_line(label, len(with_agent & set(group)), len(group)))
    return by_language, by_stars


def agent_sizes(files):
    sized = [f for f in files if f["kind"] == "agent" and f["scope"] == "root" and f["bytes"] != ""]
    if not sized:
        return {}
    lines = [int(f["nonblank_lines"]) for f in sized]
    size = [int(f["bytes"]) for f in sized]
    return {"files": len(sized), "median_lines": statistics.median(lines), "median_bytes": statistics.median(size),
            "under_10_lines": sum(1 for n in lines if n < 10), "symlinks": sum(1 for f in sized if f["mode"] == "120000")}


def added_months():
    path = HERE / "r1-dates.csv"
    if not path.exists():
        return {}
    first = {}
    for row in csv.DictReader(path.open()):
        month = row["first_added"][:7] if row["note"] == "" else row["note"]
        if row["repo"] not in first or month < first[row["repo"]]:
            first[row["repo"]] = month
    return dict(sorted(Counter(first.values()).items()))


def analyze():
    repos, files = load()
    names = {r["repo"] for r in repos}
    total = len(repos)
    sets = {key: value & names for key, value in repo_sets(files).items()}
    agent_root = sets.get(("agent", "any", "root"), set())
    policy_root = sets.get(("policy", "any", "root"), set())
    primary_a = share_line("agent instruction file (root)", len(agent_root), total)
    primary_p = share_line("policy document (root)", len(policy_root), total)
    by_language, by_stars = strata(repos, agent_root)
    contributing = [f for f in files if f["class"] == "contributing" and f["scope"] == "root" and f["names_ai"] != ""]
    ai_named = {f["repo"] for f in contributing if f["names_ai"] == "1"}
    return {
        "sample": total,
        "primary_a": primary_a,
        "primary_p": primary_p,
        "agent_common": primary_a["share"] >= 25 and primary_a["low"] >= 20,
        "policy_common": primary_p["low"] >= 50,
        "gate_stage2": len(agent_root) >= 60,
        "agent_classes": [share_line(c, len(sets.get(("agent", c, "root"), set())), total) for c in AGENT_CLASSES],
        "policy_classes": [share_line(c, len(sets.get(("policy", c, "root"), set())), total) for c in POLICY_CLASSES],
        "policy_no_template": share_line("policy document without PR templates", len(sets.get(("policy", "no_template", "root"), set())), total),
        "agent_any_scope": share_line("agent instruction file (root or nested)", len(sets.get(("agent", "any", "any"), set())), total),
        "both": share_line("both", len(agent_root & policy_root), total),
        "agent_only": share_line("agent file only", len(agent_root - policy_root), total),
        "policy_only": share_line("policy document only", len(policy_root - agent_root), total),
        "neither": share_line("neither", total - len(agent_root | policy_root), total),
        "by_language": by_language,
        "by_stars": by_stars,
        "agent_sizes": agent_sizes(files),
        "contributing_names_ai": share_line("contributing guide names AI tools", len(ai_named), len({f["repo"] for f in contributing})),
        "added_months": added_months(),
    }


def fmt(line):
    return f"| {line['label']} | {line['hits']} / {line['total']} | {line['share']:.1f}% | {line['low']:.1f}% to {line['high']:.1f}% |"


def report(result):
    head = "| | repositories | share | Wilson 95% |\n|---|---|---|---|"
    out = ["# R1 results: how common the documents are", "",
           f"Sample: {result['sample']} valid repositories in the preregistered order.", "",
           "## Verdict", "", head, fmt(result["primary_a"]), fmt(result["primary_p"]), "",
           f"- Agent instruction files common (25% or more, lower bound 20% or more): **{'yes' if result['agent_common'] else 'no'}**",
           f"- Policy documents common (lower bound 50% or more): **{'yes' if result['policy_common'] else 'no'}**",
           f"- Gate to stage 2 (60 or more repositories with a root agent file): **{'passed' if result['gate_stage2'] else 'not passed'}**",
           "", "## Agent instruction files by class (root scope)", "", head]
    out += [fmt(line) for line in result["agent_classes"]] + [fmt(result["agent_any_scope"])]
    out += ["", "## Policy documents by class (root scope)", "", head]
    out += [fmt(line) for line in result["policy_classes"]] + [fmt(result["policy_no_template"])]
    out += ["", "## Combination", "", head]
    out += [fmt(result[key]) for key in ("both", "agent_only", "policy_only", "neither")]
    out += ["", "## Agent instruction file by language and stars", "", head]
    out += [fmt(line) for line in result["by_language"] + result["by_stars"]]
    out += ["", "## Other", "", head, fmt(result["contributing_names_ai"]), ""]
    sizes = result["agent_sizes"]
    if sizes:
        out.append(f"- Root agent files read: {sizes['files']}; median {sizes['median_lines']} non-blank lines, "
                   f"{sizes['median_bytes']} bytes; {sizes['under_10_lines']} under 10 lines; {sizes['symlinks']} symlinks.")
    if result["added_months"]:
        months = ", ".join(f"{month}: {count}" for month, count in result["added_months"].items())
        out.append(f"- Month the first root agent file was added, by repository: {months}.")
    return "\n".join(out) + "\n"


def main():
    result = analyze()
    (HERE / "results-r1.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-r1.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
