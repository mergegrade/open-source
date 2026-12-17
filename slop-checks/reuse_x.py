"""Reuse list experiment, step 1: X per function comment (REUSE-PREREGISTRATION.md), from reuse-f.csv and one
reader's (Claude's) decisions for comments without an agreed name. Writes reuse-x.csv. python3 reuse_x.py"""
import csv
import os

csv.field_size_limit(10 ** 9)
HERE = os.path.dirname(os.path.abspath(__file__))

# Reader (Claude), comments with no agreed name and a non-empty F: the F name the comment clearly describes, or None
READER = {
    "1948278674": (None, "comment links an implementation in test/steps/common.py; no F name is it"),
    "2140641731": (None, "comment asks to import from @openllm/models; F has only UI calls"),
    "2173822672": (None, "comment asks for existing value-pending logic; no F name clearly is it"),
    "2179488973": (None, "comment points at a selector hook in modelsByType.ts; the hook is not in F"),
    "2256445341": (None, "comment asks for existing logger test utilities; none in F"),
    "2382671520": ("getNotificationsCount", "comment: 'existing get notification count method on the state model'"),
    "2495159232": (None, "comment asks to pick one of several name helpers; F has none of them"),
    "2496458837": ("createOrAddToGroup", "comment points at functions in groups.ts; createOrAddToGroup (groups.ts) is newly called in the commented file"),
    "2545566302": ("getAnthropicThinkingBudget", "comment: reuse the budgetTokens calculation; getAnthropicThinkingBudget is newly called in the commented file"),
    "2667321562": (None, "commented file is Rust; not indexed"),
    "2682466351": (None, "comment asks to delegate to an overload of the same method; not in F"),
    "2690507131": ("showTab", "comment: new code duplicates selectTab/showTab; merged code calls showTab in App.js"),
    "2718867726": (None, "commented file is C#; not indexed"),
    "2847061631": (None, "comment asks for existing scroll behaviour; no F name is it"),
    "2854729900": (None, "comment suggests renderAsPlaintext / existing link parsing; neither in F"),
    "2937473721": (None, "comment links server.py download(); download is not in F"),
    "2963249670": (None, "comment asks not to duplicate a file; no single function"),
    "2964384926": (None, "comment asks to reuse network-removal logic; F has only delete"),
    "2975567332": (None, "comment points at Strings.java methods; none in F"),
}


def main():
    out = []
    for r in csv.DictReader(open(os.path.join(HERE, "reuse-f.csv"))):
        f = [n for n in r["f"].split(";") if n]
        row = {"comment_id": r["comment_id"], "repo": r["repo"], "pr": r["pr"], "named": r["named"], "f_size": len(f)}
        if r["status"] != "ok":
            row.update(x="", x_from="", reason=f"no data: {r['error']}")
        elif r["named"] and r["named_in_f"] == "1":
            row.update(x=r["named"].split(".")[-1], x_from="name_and_f", reason="agreed name newly called by the merged code")
        elif r["named"]:
            row.update(x="", x_from="", reason="agreed name not among F (merged code does not newly call it, or it is not a "
                                                 "function of at least 3 lines in a checked path at base)")
        elif not f:
            row.update(x="", x_from="", reason="no agreed name and F empty")
        else:
            x, why = READER[r["comment_id"]]
            row.update(x=x or "", x_from="reader" if x else "", reason=why)
        out.append(row)
    with open(os.path.join(HERE, "reuse-x.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, ["comment_id", "repo", "pr", "named", "f_size", "x", "x_from", "reason"])
        w.writeheader()
        w.writerows(out)
    print(sum(bool(r["x"]) for r in out), "of", len(out), "with X")


if __name__ == "__main__":
    main()
