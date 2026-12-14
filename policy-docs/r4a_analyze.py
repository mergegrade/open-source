"""R4a analysis: how often review comments cite a project document.

Reads ../grader-validity/v4-comments.jsonl and v4-labels-final.jsonl; writes r4a-hits.csv,
r4a-check-sample.csv, results-r4a.md and results-r4a.json. When r4a-handcheck.csv exists
(id, cites_project_doc, note) the hand-checked numbers are reported beside the rule-based ones.
"""
import csv
import json
import random
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "grader-validity"
SEED = 20261214
RESAMPLES = 2000

FENCE = re.compile(r"```.*?```", re.S)
STRICT = {
    "file_name": re.compile(
        r"\bCONTRIBUTING\b|\bcontributing\.(md|rst)\b|AGENTS\.md|CLAUDE\.md|copilot-instructions|\.cursorrules|cursor rules",
    ),
    "named_guide": re.compile(
        r"\b(style[- ]?guide|coding (style|standards?|conventions?|guidelines?)|code style"
        r"|contribut(ing|ion) (guide|guidelines|docs?)|(developer|development|maintainer) (guide|docs)"
        r"|guidelines?)\b", re.I,
    ),
    "link": re.compile(
        r"https?://\S*(contributing|style-?guide|coding[-_]?(style|standards|conventions)|guidelines|conventions"
        r"|agents\.md|claude\.md)\S*", re.I,
    ),
}
EXTERNAL = re.compile(r"\bPEP[- ]?(8|257)\b|\bnumpydoc\b|\b(google|airbnb)('s)? (python |javascript |js )?style\b", re.I)
BROAD = re.compile(
    r"\bconventions?\b|\bwe (usually|typically|generally|always|never|prefer|tend to|try to|avoid)\b"
    r"|\bin (this|the|our) (repo|repository|codebase|code base|project)\b|\belsewhere\b"
    r"|\brest of the (code|codebase|code base|file|repo|project)\b|\bconsistent with\b", re.I,
)


def clean(body):
    """Drop fenced code and suggestion blocks: a file name inside code is not a citation."""
    return FENCE.sub(" ", body or "")


def match(body):
    """Return (strict class or '', external, broad, snippet) for one comment body."""
    text = clean(body)
    for name, pattern in STRICT.items():
        found = pattern.search(text)
        if found:
            start, end = max(0, found.start() - 60), min(len(text), found.end() + 60)
            return name, bool(EXTERNAL.search(text)), True, " ".join(text[start:end].split())
    return "", bool(EXTERNAL.search(text)), bool(BROAD.search(text)), ""


def load():
    labels = {str(json.loads(line)["id"]): json.loads(line)["label"] for line in (DATA / "v4-labels-final.jsonl").open()}
    rows = []
    for line in (DATA / "v4-comments.jsonl").open():
        comment = json.loads(line)
        key = str(comment["id"])
        if key in labels:
            strict, external, broad, snippet = match(comment["body"])
            rows.append({"id": key, "repo": comment["repo"], "pr": comment["pr"], "label": labels[key],
                         "strict": strict, "external": int(external), "broad": int(broad), "snippet": snippet})
    return rows


def share(rows, label, key):
    group = [r for r in rows if r["label"] == label]
    hits = sum(1 for r in group if r[key])
    return hits, len(group), (100 * hits / len(group) if group else 0.0)


def bootstrap(rows, key):
    """95% interval for the M share and the M minus O difference, resampling repositories."""
    by_repo = defaultdict(list)
    for r in rows:
        by_repo[r["repo"]].append(r)
    repos = sorted(by_repo)
    rng = random.Random(SEED)
    m_shares, diffs = [], []
    for _ in range(RESAMPLES):
        drawn = [r for repo in rng.choices(repos, k=len(repos)) for r in by_repo[repo]]
        _, m_total, m_share = share(drawn, "M", key)
        _, o_total, o_share = share(drawn, "O", key)
        if m_total and o_total:
            m_shares.append(m_share)
            diffs.append(m_share - o_share)
    m_shares.sort()
    diffs.sort()
    pick = lambda values, q: values[min(len(values) - 1, int(q * len(values)))]
    return (pick(m_shares, 0.025), pick(m_shares, 0.975)), (pick(diffs, 0.025), pick(diffs, 0.975))


def repo_documents():
    """Which of the 28 repositories have each kind of document today (R1 rules), if collected."""
    path = HERE / "r4a-files.csv"
    have = defaultdict(set)
    if not path.exists():
        return have
    for f in csv.DictReader(path.open()):
        if f["scope"] == "root":
            have[f["repo"]].add("agent" if f["kind"] == "agent" else f["class"])
    return have


def handcheck(rows):
    path = HERE / "r4a-handcheck.csv"
    if not path.exists():
        return None
    marks = {r["id"]: r["cites_project_doc"] == "1" for r in csv.DictReader(path.open())}
    hits = [r for r in rows if r["strict"] and r["id"] in marks]
    m_true = sum(1 for r in hits if r["label"] == "M" and marks[r["id"]])
    o_true = sum(1 for r in hits if r["label"] == "O" and marks[r["id"]])
    misses = [r for r in rows if not r["strict"] and r["id"] in marks]
    return {"strict_hits_read": len(hits), "m_true": m_true, "o_true": o_true,
            "non_hits_read": len(misses), "missed": sum(1 for r in misses if marks[r["id"]])}


def analyze(rows):
    result = {"comments": len(rows)}
    for key in ("strict", "external", "broad"):
        m_hits, m_total, m_share = share(rows, "M", key)
        o_hits, o_total, o_share = share(rows, "O", key)
        m_ci, diff_ci = bootstrap(rows, key)
        result[key] = {"m": [m_hits, m_total, m_share], "o": [o_hits, o_total, o_share],
                       "m_ci": m_ci, "diff": m_share - o_share, "diff_ci": diff_ci}
    result["used_in_review"] = result["strict"]["m"][2] >= 10
    result["strict_classes"] = {name: sum(1 for r in rows if r["strict"] == name) for name in STRICT}
    have = repo_documents()
    per_repo = []
    for repo in sorted({r["repo"] for r in rows}):
        group = [r for r in rows if r["repo"] == repo]
        m_hits, m_total, _ = share(group, "M", "strict")
        o_hits, o_total, _ = share(group, "O", "strict")
        per_repo.append({"repo": repo, "m": f"{m_hits} / {m_total}", "o": f"{o_hits} / {o_total}",
                         "documents": ", ".join(sorted(have.get(repo, []))) or ("none" if have else "not collected")})
    result["per_repo"] = per_repo
    result["handcheck"] = handcheck(rows)
    return result


def line(name, part):
    return (f"| {name} | {part['m'][0]} / {part['m'][1]} ({part['m'][2]:.1f}%) | {part['m_ci'][0]:.1f}% to {part['m_ci'][1]:.1f}% "
            f"| {part['o'][0]} / {part['o'][1]} ({part['o'][2]:.1f}%) | {part['diff']:+.1f} ({part['diff_ci'][0]:+.1f} to {part['diff_ci'][1]:+.1f}) |")


def report(result):
    out = ["# R4a results: are the documents cited in code review", "",
           f"Comments: {result['comments']} labelled top-level human review comments in 28 repositories.", "",
           "| measure | M comments | 95% (repositories resampled) | O comments | M minus O, points |", "|---|---|---|---|---|",
           line("cites a document (strict, primary)", result["strict"]),
           line("names an external standard", result["external"]),
           line("document or convention appeal (broad)", result["broad"]), "",
           f"**Verdict:** documents are {'used in review' if result['used_in_review'] else 'rarely cited in review'} "
           f"(bar: strict share among M of 10% or more).", "",
           "Strict hits by class: " + ", ".join(f"{name} {count}" for name, count in result["strict_classes"].items()) + ".", ""]
    check = result["handcheck"]
    if check:
        out += ["## Hand check", "",
                f"- Strict hits read: {check['strict_hits_read']}; citing a project document: M {check['m_true']}, O {check['o_true']}.",
                f"- M comments without a hit read: {check['non_hits_read']}; missed citations: {check['missed']}.", ""]
    out += ["## Per repository (strict)", "", "| repository | M citing / M | O citing / O | documents at head |", "|---|---|---|---|"]
    out += [f"| {r['repo']} | {r['m']} | {r['o']} | {r['documents']} |" for r in result["per_repo"]]
    return "\n".join(out) + "\n"


def write_outputs(rows):
    with (HERE / "r4a-hits.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=["id", "repo", "pr", "label", "strict", "external", "broad", "snippet"])
        writer.writeheader()
        writer.writerows(r for r in rows if r["strict"] or r["external"] or r["broad"])
    non_hits = sorted(r["id"] for r in rows if r["label"] == "M" and not r["strict"])
    sample = random.Random(SEED).sample(non_hits, min(100, len(non_hits)))
    with (HERE / "r4a-check-sample.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["id"])
        writer.writerows([i] for i in sample)


def main():
    rows = load()
    write_outputs(rows)
    result = analyze(rows)
    (HERE / "results-r4a.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-r4a.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
