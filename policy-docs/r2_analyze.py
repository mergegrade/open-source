"""R2 analysis: do the documents carry maintainability rules.

Reads r2-docs.csv, r2-done.jsonl, r2-rules.jsonl and, when present, r2-audit-result.csv
(item, category) and r2-recall.csv (doc_id, missed). Writes results-r2.md, results-r2.json
and r2-recall-sample.csv. Verdict rules: PREREGISTRATION-R2-R3A.md.
"""
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from r1_analyze import wilson

HERE = Path(__file__).resolve().parent
SEED = 20261214
COUNT_KEYS = ("commands", "process", "format", "other")


def load():
    docs = {r["doc_id"]: r for r in csv.DictReader((HERE / "r2-docs.csv").open()) if not r["duplicate_of"]}
    done = {}
    for line in (HERE / "r2-done.jsonl").open():
        entry = json.loads(line)
        if entry["doc_id"] in docs and (entry["status"] == "ok" or entry["doc_id"] not in done):
            done[entry["doc_id"]] = entry
    rules = [json.loads(line) for line in (HERE / "r2-rules.jsonl").open()]
    return docs, done, rules


def doc_type(doc):
    return "agent" if doc["kind"] == "agent" else doc["class"]


def repo_share(docs, done, group, kind):
    """Repositories of a group with at least one labelled document of a kind, and those with a rule in one."""
    labelled, with_rule = set(), set()
    for doc_id, entry in done.items():
        doc = docs[doc_id]
        if entry["status"] != "ok" or doc["group"] not in group or doc_type(doc) != kind:
            continue
        labelled.add(doc["repo"])
        if entry["maintainability"] > 0:
            with_rule.add(doc["repo"])
    low, high = wilson(len(with_rule), len(labelled))
    share = 100 * len(with_rule) / len(labelled) if labelled else 0.0
    return {"with_rule": len(with_rule), "repositories": len(labelled), "share": share, "low": 100 * low, "high": 100 * high}


def placement(docs, done):
    """In group A repositories with both kinds labelled: where the maintainability rules sit."""
    agent, policy, has_agent, has_policy = set(), set(), set(), set()
    for doc_id, entry in done.items():
        doc = docs[doc_id]
        if entry["status"] != "ok" or doc["group"] != "A":
            continue
        is_agent = doc["kind"] == "agent"
        (has_agent if is_agent else has_policy).add(doc["repo"])
        if entry["maintainability"] > 0:
            (agent if is_agent else policy).add(doc["repo"])
    both_kinds = has_agent & has_policy
    return {"repositories": len(both_kinds), "agent_only": len((agent - policy) & both_kinds),
            "policy_only": len((policy - agent) & both_kinds), "both": len(agent & policy & both_kinds),
            "none": len(both_kinds - agent - policy)}


def audit():
    path = HERE / "r2-audit-result.csv"
    if not path.exists():
        return None
    rows = list(csv.DictReader(path.open()))
    agree = sum(1 for r in rows if r["category"].strip().lower() == "maintainability")
    return {"items": len(rows), "maintainability": agree, "share": 100 * agree / len(rows) if rows else 0.0}


def recall(docs, done):
    empty = sorted(d for d, e in done.items() if e["status"] == "ok" and e["maintainability"] == 0)
    sample = random.Random(SEED).sample(empty, min(20, len(empty)))
    with (HERE / "r2-recall-sample.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["doc_id", "repo", "path"])
        writer.writerows([d, docs[d]["repo"], docs[d]["path"]] for d in sample)
    path = HERE / "r2-recall.csv"
    if not path.exists():
        return None
    rows = list(csv.DictReader(path.open()))
    return {"read": len(rows), "missed": sum(1 for r in rows if r["missed"] == "1")}


def analyze():
    docs, done, rules = load()
    ok = {d: e for d, e in done.items() if e["status"] == "ok"}
    primary = repo_share(docs, done, {"A"}, "agent")
    by_type = defaultdict(lambda: Counter())
    for doc_id, entry in ok.items():
        kind = doc_type(docs[doc_id])
        by_type[kind]["documents"] += 1
        by_type[kind]["maintainability"] += entry["maintainability"]
        for key in COUNT_KEYS:
            by_type[kind][key] += entry[key]
    checkable_repos = {docs[r["doc_id"]]["repo"] for r in rules if r["checkable"] == "yes" and r["doc_id"] in ok}
    audit_result = audit()
    carries = primary["share"] >= 50 and primary["low"] >= 40
    return {
        "documents": len(docs), "labelled": len(ok), "failed": len(done) - len(ok), "not_run": len(docs) - len(done),
        "dropped_quotes": sum(e["dropped"] for e in ok.values()), "cut": sum(e["cut"] for e in ok.values()),
        "list_price": round(sum(e["cost"] for e in done.values()), 2),
        "primary": primary, "carries_maintainability": carries,
        "audit": audit_result, "audit_passed": bool(audit_result and audit_result["share"] >= 85),
        "recall": recall(docs, done),
        "contributing_a": repo_share(docs, done, {"A"}, "contributing"),
        "contributing_p": repo_share(docs, done, {"P"}, "contributing"),
        "contributing_all": repo_share(docs, done, {"A", "P"}, "contributing"),
        "style_guide_all": repo_share(docs, done, {"A", "P"}, "style_guide"),
        "by_type": {kind: dict(counter) for kind, counter in by_type.items()},
        "criteria": dict(Counter(r["criterion"] for r in rules if r["doc_id"] in ok).most_common()),
        "rules": sum(1 for r in rules if r["doc_id"] in ok),
        "checkable_rules": sum(1 for r in rules if r["checkable"] == "yes" and r["doc_id"] in ok),
        "repositories_with_checkable_rule": len(checkable_repos),
        "placement": placement(docs, done),
    }


def share_row(label, part):
    return (f"| {label} | {part['with_rule']} / {part['repositories']} | {part['share']:.1f}% "
            f"| {part['low']:.1f}% to {part['high']:.1f}% |")


def verdict_line(r):
    """The preregistered verdict; withheld when the precision check ran and did not pass."""
    bar = "(bar: 50% or more, lower bound 40% or more)"
    if r["audit"] and not r["audit_passed"]:
        return ("**Verdict: none.** The precision check did not pass, so by the preregistration the labeller's result "
                f"is not used; the shares above are for reference only {bar}.")
    carried = "carry" if r["carries_maintainability"] else "do not carry (at this bar)"
    return f"**Verdict:** agent instruction files {carried} maintainability rules {bar}."


def report(r):
    out = ["# R2 results: do the documents carry maintainability rules", "",
           f"Documents: {r['documents']} unique; labelled {r['labelled']}, failed {r['failed']}, not run {r['not_run']}. "
           f"Quotes dropped as not in the text: {r['dropped_quotes']}. Texts cut at 48,000 characters: {r['cut']}. "
           f"List price US${r['list_price']}.", "",
           "| repositories with at least one maintainability rule in | repositories | share | Wilson 95% |", "|---|---|---|---|",
           share_row("agent instruction files (group A, primary)", r["primary"]),
           share_row("contributing guide (group A)", r["contributing_a"]),
           share_row("contributing guide (group P)", r["contributing_p"]),
           share_row("contributing guide (both groups)", r["contributing_all"]),
           share_row("style guide (both groups)", r["style_guide_all"]), "",
           verdict_line(r), ""]
    if r["audit"]:
        out.append(f"- Precision check: Aside called {r['audit']['maintainability']} of {r['audit']['items']} quoted rules maintainability "
                   f"({r['audit']['share']:.1f}%); bar 85%: {'passed' if r['audit_passed'] else 'not passed'}.")
    else:
        out.append("- Precision check: not run yet; the result is not to be used until it passes.")
    if r["recall"]:
        out.append(f"- Recall check: {r['recall']['missed']} of {r['recall']['read']} documents without a rule hold a clear one"
                   f"{' (shares are lower bounds)' if r['recall']['missed'] > 3 else ''}.")
    out += ["", "## Rules per document type", "", "| type | documents | maintainability | commands | process | format | other |", "|---|---|---|---|---|---|---|"]
    for kind, c in sorted(r["by_type"].items()):
        out.append(f"| {kind} | {c.get('documents', 0)} | {c.get('maintainability', 0)} | {c.get('commands', 0)} | {c.get('process', 0)} "
                   f"| {c.get('format', 0)} | {c.get('other', 0)} |")
    out += ["", "Counts outside maintainability are the labeller's tallies without quotes.", "",
            "## Maintainability rules", "",
            f"- {r['rules']} quoted rules; {r['checkable_rules']} checkable by a program; "
            f"{r['repositories_with_checkable_rule']} repositories have at least one checkable rule.",
            "- By criterion: " + ", ".join(f"{name} {count}" for name, count in r["criteria"].items()) + ".",
            f"- Placement in the {r['placement']['repositories']} group A repositories with both kinds labelled: agent file only "
            f"{r['placement']['agent_only']}, policy document only {r['placement']['policy_only']}, both {r['placement']['both']}, "
            f"neither {r['placement']['none']}."]
    return "\n".join(out) + "\n"


def main():
    result = analyze()
    (HERE / "results-r2.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-r2.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
