"""S3b, analysis (PREREGISTRATION-S3B.md): does the gate agree with maintainers' merge decisions on
a new sample of 100 repositories?

Reads s3b-prs.csv (and s3-prs.csv for the pooled table). Writes results-s3b.md and results-s3b.json.
Pairs, shares and intervals are S3's (s3_analyze.py).

  python3 s3b_analyze.py
"""
import json
from pathlib import Path

import s3_analyze as s3

HERE = Path(__file__).resolve().parent
PRIMARY = "gate"
BESIDE = ("lines", "score", "min_delta", "size_warning")
PARTS = ("gate_new", "gate_changed")   # the gate's two halves, measured by the gate's own rule
NAMES = {"separates beyond size": "confirmed", "separates, not beyond size": "holds, not beyond size",
         "separates, size control not readable": "holds, size control not readable", "not shown": "not confirmed", "no verdict": "no verdict"}
ACTIONS = {"confirmed": "The gate agrees with what maintainers merge, beyond size: a mock-up that leads with the gate result; the owner decides on it and on any public wording.",
           "holds, not beyond size": "Agrees, not separable from size: reported as that, no product change from this alone.",
           "holds, size control not readable": "Agrees, not separable from size: reported as that, no product change from this alone.",
           "not confirmed": "S3's lead did not repeat: no product signal is said to agree with merge decisions; this line of experiments stops.",
           "no verdict": "S3's lead did not repeat: no product signal is said to agree with merge decisions; this line of experiments stops."}


def graded(rows):
    return [row for row in rows if row.get("role") == "test"]


def part(rows, column):
    """The gate's rule applied to one half of it: S3's table of signals is left as it is, so the
    half is measured as `gate` on rows that carry the half in that column."""
    measured = s3.measure(s3.repo_pairs([dict(row, gate=row.get(column, "")) for row in rows]), PRIMARY)
    return dict(measured, signal=column)


def lines_against(pairs_by_repo):
    """Only the pairs where changed lines favour the closed PR (the merged one is the larger)."""
    kept = {repo: [pair for pair in pairs if s3.outcome(pair, "lines") == 1] for repo, pairs in pairs_by_repo.items()}
    return {repo: pairs for repo, pairs in kept.items() if pairs}


def analyse(new, old):
    rows = graded(new)
    pairs = s3.repo_pairs(rows)
    primary = s3.measure(pairs, PRIMARY)
    verdict = NAMES[primary["verdict"]]
    known = s3.repo_pairs([row for row in rows if row.get("head_rule") != "first_source_commit"])
    return {"counts": {"rows": len(new), "status": dict(s3.Counter(row["status"] for row in rows)), "repos_with_pairs": len(pairs)},
            "primary": primary, "verdict": verdict, "action": ACTIONS[verdict],
            "beside": [s3.measure(pairs, signal) for signal in BESIDE] + [part(rows, column) for column in PARTS],
            "gate_in_parts": {"pairs where changed lines favour the closed PR": s3.measure(lines_against(pairs), PRIMARY),
                              "PRs whose first-opened commit is known": s3.measure(known, PRIMARY),
                              "pooled with S3's test repositories (a summary, not a test)": s3.measure(s3.repo_pairs(rows + graded(old)), PRIMARY)}}


def report(result):
    c = result["counts"]
    out = ["# S3b: results", "", "Written by `s3b_analyze.py`. Rules: `PREREGISTRATION-S3B.md`.", "",
           f"Rows {c['rows']}, status {c['status']}, {c['repos_with_pairs']} repositories with at least one pair.", "",
           f"## Primary: the gate. Verdict: **{result['verdict']}**", "", s3.table([result["primary"]]), "",
           "The last column is S3's name for the same rule (separates beyond size = confirmed; not shown = not confirmed).", "",
           f"What the preregistered table says: {result['action']}", "", "## Beside (no verdict is read from these)", "", s3.table(result["beside"]), ""]
    for name, measured in result["gate_in_parts"].items():
        out += [f"**Gate, {name}**", "", s3.table([measured]), ""]
    return "\n".join(out)


def main():
    result = analyse(s3.read_csv("s3b-prs.csv"), s3.read_csv("s3-prs.csv"))
    (HERE / "results-s3b.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-s3b.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
