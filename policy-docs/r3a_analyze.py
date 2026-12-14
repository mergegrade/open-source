"""R3 A analysis: levels of automated means, overall and by the documents a repository has.

Reads r3a-repos.csv, r1-files.csv, r3a-handcheck.csv (repo, rule, real) and, when R2 is
done, r2-docs.csv and r2-done.jsonl for the cross table and the verdict. Writes results-r3a.md
and results-r3a.json.
"""
import csv
import json
from collections import Counter
from pathlib import Path

from r1_analyze import counts, wilson
from r2_reaudit import aside_categories, confirmed_rules
from r3a_detect import level_of

HERE = Path(__file__).resolve().parent
RULES = ("1", "2a", "2b", "3")


def load_rules(corrected):
    """Return {repo: set of rule names}; with corrected, hand-checked false hits are removed."""
    false_hits = set()
    if corrected:
        for row in csv.DictReader((HERE / "r3a-handcheck.csv").open()):
            if row["real"] == "0":
                false_hits.add((row["repo"], row["rule"]))
    found = {}
    for row in csv.DictReader((HERE / "r3a-repos.csv").open()):
        names = {rule for rule, column in zip(RULES, ("l1", "l2a", "l2b", "l3")) if row[column] == "1"}
        found[row["repo"]] = {rule for rule in names if (row["repo"], rule) not in false_hits}
    return found


def document_groups():
    agent, policy = set(), set()
    for row in csv.DictReader((HERE / "r1-files.csv").open()):
        if row["scope"] == "root" and counts(row):
            (agent if row["kind"] == "agent" else policy).add(row["repo"])
    return agent, policy


def rules_carriers(confirmed_docs=None):
    """Repositories R2 classified, split by whether their documents hold a maintainability rule.

    With confirmed_docs (R2 Amendment 1) a document holds one only when Aside confirmed a rule in it.
    """
    done_path = HERE / "r2-done.jsonl"
    if not done_path.exists():
        return None
    with_rule, classified = set(), set()
    for line in done_path.open():
        entry = json.loads(line)
        if entry["status"] != "ok":
            continue
        classified.add(entry["repo"])
        holds = entry["maintainability"] > 0 if confirmed_docs is None else entry["doc_id"] in confirmed_docs
        if holds:
            with_rule.add(entry["repo"])
    return with_rule, classified - with_rule


def confirmed_documents():
    """Documents with a rule both labellers call maintainability; None before the re-audit or when it is unusable."""
    categories = aside_categories()
    if categories is None or sum(1 for c in categories.values() if c == "unparsed") > 0.05 * len(categories):
        return None
    rules = [json.loads(line) for line in (HERE / "r2-rules.jsonl").open()]
    return {rule["doc_id"] for rule in confirmed_rules(rules, categories)}


def r2_labels_usable():
    """True when the R2 precision check ran and reached its 85% bar."""
    path = HERE / "r2-audit-result.csv"
    if not path.exists():
        return False
    rows = list(csv.DictReader(path.open()))
    return bool(rows) and sum(1 for r in rows if r["category"] == "maintainability") / len(rows) >= 0.85


def distribution(repos, rules):
    total = len(repos)
    levels = Counter(level_of(rules[r]) for r in repos)
    no_coverage = Counter(level_of(rules[r], False) for r in repos)
    open_slot = sum(1 for r in repos if "2a" not in rules[r] and "3" not in rules[r])
    below_two = levels[0] + levels[1]
    low, high = wilson(below_two, total)
    return {"total": total, "levels": [levels[i] for i in range(4)], "levels_no_coverage": [no_coverage[i] for i in range(4)],
            "below_two": below_two, "below_two_share": 100 * below_two / total if total else 0.0,
            "below_two_ci": [100 * low, 100 * high],
            "no_gate_no_review": open_slot, "no_gate_no_review_share": 100 * open_slot / total if total else 0.0}


def analyze(corrected=False):
    rules = load_rules(corrected)
    repos = sorted(rules)
    agent, policy = document_groups()
    groups = {
        "all 600": repos,
        "agent instruction file": [r for r in repos if r in agent],
        "no agent instruction file": [r for r in repos if r not in agent],
        "both kinds": [r for r in repos if r in agent and r in policy],
        "agent file only": [r for r in repos if r in agent and r not in policy],
        "policy document only": [r for r in repos if r in policy and r not in agent],
        "neither": [r for r in repos if r not in agent and r not in policy],
    }
    result = {"groups": {name: distribution(members, rules) for name, members in groups.items()}}
    carriers = rules_carriers()
    if carriers:
        with_rule, without_rule = carriers
        result["with_maintainability_rule"] = distribution(sorted(with_rule), rules)
        result["without_maintainability_rule"] = distribution(sorted(without_rule), rules)
        result["documents_without_gate"] = result["with_maintainability_rule"]["below_two_share"] >= 50
    confirmed_docs = confirmed_documents()
    if carriers and confirmed_docs is not None:
        with_rule, without_rule = rules_carriers(confirmed_docs)
        result["with_confirmed_rule"] = distribution(sorted(with_rule), rules)
        result["without_confirmed_rule"] = distribution(sorted(without_rule), rules)
        result["documents_without_gate_amended"] = result["with_confirmed_rule"]["below_two_share"] >= 50
    return result


def table(result):
    out = ["| repositories | n | level 0 | level 1 | level 2 | level 3 | below level 2 | level 2 without coverage | no maintainability gate and no AI review |",
           "|---|---|---|---|---|---|---|---|---|"]
    rows = dict(result["groups"])
    for key, label in (("with_maintainability_rule", "R2: documents carry a maintainability rule"),
                       ("without_maintainability_rule", "R2: documents carry none"),
                       ("with_confirmed_rule", "R2 Amendment 1: documents carry a confirmed rule"),
                       ("without_confirmed_rule", "R2 Amendment 1: documents carry no confirmed rule")):
        if key in result:
            rows[label] = result[key]
    for name, d in rows.items():
        lv = d["levels"]
        out.append(f"| {name} | {d['total']} | {lv[0]} | {lv[1]} | {lv[2]} | {lv[3]} | {d['below_two']} ({d['below_two_share']:.1f}%, "
                   f"{d['below_two_ci'][0]:.1f} to {d['below_two_ci'][1]:.1f}) | {d['levels_no_coverage'][2]} "
                   f"| {d['no_gate_no_review']} ({d['no_gate_no_review_share']:.1f}%) |")
    return out


def report(rule_based, corrected):
    out = ["# R3 A results: which automated means the repositories use", "",
           "Levels: 0 none, 1 formatter / linter / type checker in CI, 2 quality gate (maintainability service or",
           "coverage gate), 3 AI review or AI agent in the pull request flow. A repository has its highest level.", "",
           "## Rule-based (primary)", ""] + table(rule_based)
    out += ["", "## After the hand check of every 2a and level 3 hit", ""] + table(corrected)
    if "documents_without_gate" in rule_based:
        verdict = "yes" if rule_based["documents_without_gate"] else "no"
        bar = "(bar: half or more of the repositories whose documents carry a maintainability rule are below level 2)"
        if r2_labels_usable():
            out += ["", f"**Verdict (sample A):** documents without a quality gate: **{verdict}** {bar}."]
        else:
            out += ["", f"**Verdict (sample A): none.** The R2 labels did not pass their precision check, so the rows that use "
                        f"them are for reference only; on those labels the answer would be {verdict} {bar}."]
        if "documents_without_gate_amended" in rule_based:
            amended = "yes" if rule_based["documents_without_gate_amended"] else "no"
            out += ["", f"**Amended verdict (sample A, post hoc, R2-AMENDMENT-1.md):** documents without a quality gate: "
                        f"**{amended}**, counting only the rules Aside confirmed (same bar)."]
    else:
        out += ["", "The verdict needs R2 (which repositories' documents carry a maintainability rule) and is added then."]
    return "\n".join(out) + "\n"


def main():
    rule_based, corrected = analyze(False), analyze(True)
    (HERE / "results-r3a.json").write_text(json.dumps({"rule_based": rule_based, "corrected": corrected}, indent=1) + "\n")
    (HERE / "results-r3a.md").write_text(report(rule_based, corrected))
    print(report(rule_based, corrected))


if __name__ == "__main__":
    main()
