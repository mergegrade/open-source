"""Step 0' of SLOPC2-PREREGISTRATION.md: agreement of the two shape labellers and the P1 stop rule.

  python3 slopc2_shape.py   -> prints the report, writes slopc2-shape-agreed.csv
"""
import csv
from collections import Counter

FIELDS = ["comment_id", "split", "scope", "fit", "named", "scope_agree", "fit_agree", "named_agree"]


def rows(path):
    with open(path, newline="") as f:
        return {r["comment_id"]: r for r in csv.DictReader(f)}


def same_name(a, b):
    return a.strip().lower() == b.strip().lower()


def partial(scope, fit):
    return scope in ("lines", "expression") or fit == "small"


def main():
    kinds = {k: r for k, r in rows("slopc-kinds-agreed.csv").items() if r["kind"] == "function"}
    claude, codex = rows("slopc2-shape-claude.csv"), rows("slopc2-shape-codex.csv")
    both = [c for c in kinds if claude.get(c, {}).get("scope") and codex.get(c, {}).get("scope")]
    out, agree = [], Counter()
    for c in sorted(both):
        a, b = claude[c], codex[c]
        s, f, n = a["scope"] == b["scope"], a["fit"] == b["fit"], same_name(a["named"], b["named"])
        agree.update(scope=s, fit=f, named=n, both=s and f)
        out.append({"comment_id": c, "split": kinds[c]["split"], "scope": a["scope"] if s else "",
                    "fit": a["fit"] if f else "", "named": a["named"] if n else "",
                    "scope_agree": int(s), "fit_agree": int(f), "named_agree": int(n)})
    with open("slopc2-shape-agreed.csv", "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(out)
    n = len(both)
    agreed = [r for r in out if r["scope_agree"] and r["fit_agree"]]
    p1 = sum(partial(r["scope"], r["fit"]) for r in agreed)
    print(f"labelled by both: {n} of {len(kinds)}")
    for k in ("scope", "fit", "named", "both"):
        print(f"{k} agreement: {agree[k]}/{n} = {agree[k] / n:.1%}" if n else k)
    print("agreed on scope and fit:", len(agreed), Counter((r["scope"], r["fit"]) for r in agreed).most_common())
    print(f"P1 share (lines/expression or small): {p1}/{len(agreed)} = {p1 / len(agreed):.1%}" if agreed else "P1: none agreed")
    named = [r for r in out if r["named_agree"] and r["named"]]
    print("agreed non-empty named:", Counter(r["split"] for r in named))
    stop = []
    if n and agree["scope"] / n < 0.70:
        stop.append("scope agreement < 70%")
    if len(agreed) < 20:
        stop.append("fewer than 20 agree on scope and fit")
    elif p1 / len(agreed) < 0.60:
        stop.append("P1 share < 60%")
    print("STOP: " + "; ".join(stop) if stop else "step 0' passes")


if __name__ == "__main__":
    main()
