"""Check C development diagnosis: what happened to each located function positive, which negatives were flagged,
and an exploratory count with "partly" accepted. Exploration only: nothing here changes the preregistered rule."""
import sys
from collections import defaultdict

from slopc_analyze import NEAR, load, pair_id, wilson

CFG = {"K": 10, "API": 1}


def kept(p):
    return (p["emb_rank"] and int(p["emb_rank"]) <= CFG["K"]) or (CFG["API"] and p["api_rank"])


def covering(pairs, c):
    return [p for p in pairs if p["key"] == c["key"] and p["new_path"] == c["path"]
            and int(p["new_start"]) - NEAR <= c["line"] <= int(p["new_end"]) + NEAR and kept(p)]


def status(pairs, judged, c):
    cov = [(p, judged.get(pair_id(p))) for p in covering(pairs, c)]
    cov = [(p, j) for p, j in cov if j]
    if not cov:
        return "no unit covers the line", ""
    yes_ok = [(p, j) for p, j in cov if j["verdict"] == "yes" and j["call_ok"] == "1"]
    if yes_ok:
        return "flagged", yes_ok[0][0]["cand_name"]
    yes = [(p, j) for p, j in cov if j["verdict"] == "yes"]
    if yes:
        return "yes, call not the candidate", yes[0][0]["cand_name"]
    partly = [(p, j) for p, j in cov if j["verdict"] == "partly"]
    if partly:
        return "partly only", ", ".join(sorted({p["cand_name"] for p, _ in partly})[:3])
    return f"all {len(cov)} pairs no", ""


def flagged_keys(pairs, judged, accept, need_call=True):
    out = defaultdict(set)
    for p in pairs:
        j = judged.get(pair_id(p))
        if kept(p) and j and j["verdict"] in accept and (j["call_ok"] == "1" or not need_call):
            out[p["key"]].add((p["new_path"], int(p["new_start"]), int(p["new_end"]), p["cand_name"]))
    return out


def main():
    targets, pairs, judged, located = load("dev")
    fn = [c for c in located if c["kind"] == "function"]
    print("# Check C, development diagnosis (K 10, API 1, function+block)\n")
    print("| PR | comment path:line | outcome | candidate |\n|---|---|---|---|")
    tally = defaultdict(int)
    for c in sorted(fn, key=lambda c: (c["key"], c["path"], c["line"])):
        s, name = status(pairs, judged, c)
        tally["all pairs no" if s.startswith("all ") else s] += 1
        print(f"| {c['key']} | {c['path']}:{c['line']} | {s} | {name} |")
    print("\n" + ", ".join(f"{k}: {v}" for k, v in sorted(tally.items())) + "\n")
    neg = [k for k, t in targets.items() if t["role"] == "neg" and t["status"] == "ok"]
    fl = flagged_keys(pairs, judged, {"yes"})
    print("## Flagged negatives\n\n| PR | flagged unit | candidate |\n|---|---|---|")
    for k in neg:
        for path, s, e, name in sorted(fl.get(k, ())):
            print(f"| {k} | {path}:{s}-{e} | {name} |")
    print("\n## Exploration: accept partly as well (not a preregistered rule)\n")
    for label, accept, need in (("yes or partly, call fits", {"yes", "partly"}, True),
                                ("yes or partly, any call", {"yes", "partly"}, False)):
        fl2 = flagged_keys(pairs, judged, accept, need)
        hit = sum(any(p == c["path"] and s - NEAR <= c["line"] <= e + NEAR for p, s, e, _ in fl2.get(c["key"], ())) for c in fn)
        nk = sum(bool(fl2.get(k)) for k in neg)
        print(f"- {label}: location recall {hit}/{len(fn)} = {wilson(hit, len(fn))[0]:.0%}, "
              f"negative flag rate {nk}/{len(neg)} = {wilson(nk, len(neg))[0]:.0%}")


if __name__ == "__main__":
    sys.exit(main())
