"""R3 B analysis: what projects chose, from the two labellers' files.

Reads r3b-sample.csv, r3b-labels-claude.csv and r3b-labels-aside.csv. Writes results-r3b.md and
results-r3b.json. Verdict rules: PREREGISTRATION-R3B-R4B.md.
"""
import csv
import json
from collections import Counter
from pathlib import Path

from r1_analyze import wilson

HERE = Path(__file__).resolve().parent
LABELS = ("concluded", "document", "agent_file", "automation", "ban", "manual")
EITHER = {"automation"}  # counted when either labeller says yes; every other label needs both
MIN_CONCLUDED = 30


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def combine(first, second):
    """One thread's labels from the two labellers: both must say yes, except automation (either)."""
    out = {}
    for label in LABELS:
        a, b = first[label] == "yes", second[label] == "yes"
        out[label] = (a or b) if label in EITHER else (a and b)
    return out


def share(count, total):
    low, high = wilson(count, total)
    return {"count": count, "total": total, "share": 100 * count / total if total else 0.0, "low": 100 * low, "high": 100 * high}


def analyze():
    sample = read_csv("r3b-sample.csv")
    claude = {r["id"]: r for r in read_csv("r3b-labels-claude.csv") if r["status"] == "ok"}
    aside = {r["id"]: r for r in read_csv("r3b-labels-aside.csv") if r["status"] == "ok"}
    both = [t for t in sample if t["id"] in claude and t["id"] in aside]
    combined = {t["id"]: combine(claude[t["id"]], aside[t["id"]]) for t in both}
    concluded = [t for t in both if combined[t["id"]]["concluded"]]
    n = len(concluded)

    def count(rows, test):
        return sum(1 for t in rows if test(combined[t["id"]]))

    doc = share(count(concluded, lambda c: c["document"] or c["agent_file"]), n)
    automation = share(count(concluded, lambda c: c["automation"]), n)
    chose_doc = [t for t in concluded if combined[t["id"]]["document"] or combined[t["id"]]["agent_file"]]
    result = {
        "sampled": len(sample), "labelled_by_both": len(both), "concluded": n,
        "agreement": {label: sum(1 for t in both if claude[t["id"]][label] == aside[t["id"]][label]) for label in LABELS},
        "document_or_agent_file": doc, "automation": automation,
        "enough": n >= MIN_CONCLUDED,
        "documents_rather_than_tools": n >= MIN_CONCLUDED and doc["share"] >= 60 and automation["share"] <= 20,
        "among_concluded": {label: share(count(concluded, lambda c, k=label: c[k]), n) for label in LABELS[1:]},
        "among_all": {label: share(count(both, lambda c, k=label: c[k]), len(both)) for label in LABELS},
        "document_without_ban": share(count(concluded, lambda c: (c["document"] or c["agent_file"]) and not c["ban"]), n),
        "automation_among_document": share(count(chose_doc, lambda c: c["automation"]), len(chose_doc)),
        "by_year": {year: dict(Counter("document" if combined[t["id"]]["document"] or combined[t["id"]]["agent_file"] else "other"
                                       for t in concluded if t["created"][:4] == year))
                    for year in sorted({t["created"][:4] for t in concluded})},
        "by_kind": dict(Counter(t["kind"] for t in both)),
    }
    return result


def cell(part):
    return f"{part['count']} / {part['total']} = {part['share']:.1f}% ({part['low']:.1f}% to {part['high']:.1f}%)"


def verdict_line(r):
    bar = "(bar: a document or agent file in 60% or more of concluded threads, automation in 20% or fewer)"
    if not r["enough"]:
        return f"**Verdict: none.** {r['concluded']} threads are concluded by both labellers; the preregistration needs {MIN_CONCLUDED} {bar}."
    return f"**Verdict (sample B):** documents rather than tools: **{'yes' if r['documents_rather_than_tools'] else 'no'}** {bar}."


def report(r):
    out = ["# R3 B results: what projects chose when AI contributions became a quality problem", "",
           f"Threads sampled: {r['sampled']} ({', '.join(f'{k} {v}' for k, v in r['by_kind'].items())}); labelled by both: "
           f"{r['labelled_by_both']}; concluded by both: {r['concluded']}.", "",
           "| among concluded threads | result |", "|---|---|",
           f"| a document or an agent file (both labellers) | {cell(r['document_or_agent_file'])} |",
           f"| automation (either labeller) | {cell(r['automation'])} |", "", verdict_line(r), "",
           "## Each means", "", "| means | among concluded | among all labelled |", "|---|---|---|"]
    for label in LABELS[1:]:
        out.append(f"| {label} | {cell(r['among_concluded'][label])} | {cell(r['among_all'][label])} |")
    out += ["", f"- A document or agent file that is not a ban: {cell(r['document_without_ban'])}.",
            f"- Automation among threads that chose a document: {cell(r['automation_among_document'])}.",
            "- Agreement between the labellers, per label: "
            + ", ".join(f"{label} {count} / {r['labelled_by_both']}" for label, count in r["agreement"].items()) + ".",
            "- By year of creation (document or agent file / other): "
            + ", ".join(f"{year} {c.get('document', 0)} / {c.get('other', 0)}" for year, c in r["by_year"].items()) + "."]
    return "\n".join(out) + "\n"


def main():
    result = analyze()
    (HERE / "results-r3b.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-r3b.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
