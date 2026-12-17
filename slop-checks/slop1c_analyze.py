"""Measures and verdicts for SLOP1C-PREREGISTRATION.md (evaluation split).

  python3 -I slop1c_analyze.py   → slop1c-results.md, slop1c-results.json

Reads slop1c-labels-agreed.csv, slop1c-targets.csv, slop1c-run-targets.csv, slop1c-run-blocks.csv.
A check "flags" a PR when it shows at least one block (rank set, not skipped as convention).
"""
import csv
import json
import math
import os
from collections import defaultdict

SOURCE_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py", ".java")
NEAR = 10
CANDIDATE_PRS, REVIEWED_PRS = 520, 9283
CHECKS = [(c, s) for c in ("A", "B") for s in ("t100", "t50")]


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - h), min(1.0, c + h))


def line_of(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def near(block, path, line):
    sides = [(block["path"], int(block["start"]), int(block["end"]))]
    if block["clone_kind"] == "within_pr":
        sides.append((block["other_path"], int(block["other_start"]), int(block["other_end"])))
    return any(p == path and s - NEAR <= line <= e + NEAR for p, s, e in sides)


def verdict(loc, neg, lift, n_loc, n_neg):
    if n_loc < 60 or n_neg < 120:
        return "no verdict"
    ok = loc[0] >= 0.30 and loc[1] >= 0.20 and neg[0] <= 0.05 and neg[2] <= 0.08 and lift >= 5
    return "shown" if ok else "not shown"


def main():
    labels = [r for r in rows("slop1c-labels-agreed.csv") if r["split"] == "eval" and r["bot"] == "0"]
    targets = {r["key"]: r for r in rows("slop1c-targets.csv")}
    status = {r["key"]: r for r in rows("slop1c-run-targets.csv")}
    blocks = defaultdict(list)
    seen = set()
    for b in rows("slop1c-run-blocks.csv"):
        sig = tuple(b.values())
        if sig in seen:  # a target re-run after its process was killed wrote its blocks twice
            continue
        seen.add(sig)
        if b["skipped"] == "0" and b["rank"]:
            blocks[(b["key"], b["check"], b["set"])].append(b)
    ok = {k for k, r in status.items() if r["status"] == "ok"}
    pos_targets = [k for k, t in targets.items() if t["role"] == "pos"]
    neg_targets = [k for k, t in targets.items() if t["role"] == "neg"]
    unfetchable = sum(status.get(k, {}).get("status") in ("unfetchable", "error") for k in pos_targets)
    # Targets with no row at all were never finished (the runner was stopped on them); they count as errors.
    not_run = sorted(k for k in targets if k not in status)
    unfetchable += sum(k in pos_targets for k in not_run)
    key_of = {(t["repo"], t["pr"], t["commit"]): k for k, t in targets.items() if t["role"] == "pos"}

    res = {"counts": {}, "checks": {}}
    for cls in ("existing", "within_pr"):
        located = []
        for r in labels:
            if r["class"] != cls:
                continue
            k = key_of.get((r["repo"], r["pr"], r["original_commit_id"]))
            line = line_of(r["line"])
            if k in ok and r["path"].endswith(SOURCE_EXT) and line:
                located.append((k, r["path"], line, r["key"]))
        res["counts"][f"{cls}_comments"] = sum(r["class"] == cls for r in labels)
        res["counts"][f"{cls}_located"] = len(located)
        res[f"_{cls}"] = located
    res["counts"]["library_comments"] = sum(r["class"] == "library" for r in labels)
    res["counts"]["pos_targets"] = len(pos_targets)
    res["counts"]["pos_unfetchable_or_error"] = unfetchable
    res["counts"]["neg_ok"] = sum(k in ok for k in neg_targets)
    res["counts"]["not_run"] = len(not_run)
    res["not_run"] = not_run
    pos_prs = defaultdict(list)
    for k in pos_targets:
        pos_prs[(targets[k]["repo"], targets[k]["pr"])].append(k)
    eval_candidate_prs = len({r["key"] for r in rows("slop1c-candidates.csv") if r["split"] == "eval"})
    base_rate = CANDIDATE_PRS / REVIEWED_PRS * (len(pos_prs) / eval_candidate_prs if eval_candidate_prs else 0)

    for check, s in CHECKS:
        hit = lambda k: bool(blocks.get((k, check, s)))
        loc = res["_existing"]
        k_loc = sum(any(near(b, path, line) for b in blocks.get((k, check, s), [])) for k, path, line, _ in loc)
        loc_w = wilson(k_loc, len(loc))
        wl = res["_within_pr"]
        k_wl = sum(any(near(b, path, line) for b in blocks.get((k, check, s), [])) for k, path, line, _ in wl)
        prs_ok = [ks for ks in pos_prs.values() if any(k in ok for k in ks)]
        k_pr = sum(any(hit(k) for k in ks if k in ok) for ks in prs_ok)
        pr_w = wilson(k_pr, len(prs_ok))
        negs = [k for k in neg_targets if k in ok]
        k_neg = sum(hit(k) for k in negs)
        neg_w = wilson(k_neg, len(negs))
        lift = pr_w[0] / neg_w[0] if neg_w[0] else float("inf")
        prec = pr_w[0] * base_rate / (pr_w[0] * base_rate + neg_w[0] * (1 - base_rate)) if (pr_w[0] or neg_w[0]) else 0
        cc = {"pos_near": [], "neg": []}
        for k, path, line, _ in loc:
            for b in blocks.get((k, check, s), []):
                if near(b, path, line) and b["cochange_any"] not in ("", "0"):
                    cc["pos_near"].append(int(b["cochange_both"]) / int(b["cochange_any"]))
        for k in negs:
            for b in blocks.get((k, check, s), []):
                if b["cochange_any"] not in ("", "0"):
                    cc["neg"].append(int(b["cochange_both"]) / int(b["cochange_any"]))
        mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None
        res["checks"][f"{check} {s}"] = {
            "location_recall": [k_loc, len(loc), *map(lambda x: round(x, 3), loc_w)],
            "within_pr_location_recall": [k_wl, len(wl)],
            "pr_recall": [k_pr, len(prs_ok), *map(lambda x: round(x, 3), pr_w)],
            "negative_flag_rate": [k_neg, len(negs), *map(lambda x: round(x, 3), neg_w)],
            "lift": round(lift, 2) if lift != float("inf") else "inf",
            "implied_precision": round(prec, 3),
            "cochange_mean": {"pos_near": mean(cc["pos_near"]), "pos_near_n": len(cc["pos_near"]), "neg": mean(cc["neg"]), "neg_n": len(cc["neg"])},
            "verdict": verdict(loc_w, neg_w, lift, len(loc), len(negs)),
        }
    res["base_rate"] = round(base_rate, 4)
    for c in ("_existing", "_within_pr"):
        res.pop(c)
    json.dump(res, open("slop1c-results.json", "w"), indent=1)
    lines = ["# Check 1c, step 1: results (evaluation split)", "", "Counts: " + ", ".join(f"{k} {v}" for k, v in res["counts"].items()), "",
             "Not run (stopped after running out of memory or time on the largest repositories): " + (", ".join(res["not_run"]) or "none"), "",
             "| check | location recall (existing) | PR recall | negative flag rate | lift | implied precision | verdict |", "| --- | --- | --- | --- | --- | --- | --- |"]
    pct = lambda v: f"{v[0]}/{v[1]} = {v[2]:.0%} [{v[3]:.0%}, {v[4]:.0%}]"
    for name, m in res["checks"].items():
        lines.append(f"| {name} | {pct(m['location_recall'])} | {pct(m['pr_recall'])} | {pct(m['negative_flag_rate'])} | {m['lift']} | {m['implied_precision']:.0%} | {m['verdict']} |")
    lines += ["", f"Base rate used for implied precision: {res['base_rate']:.2%}.", "", "Co-change (auxiliary, no verdict): mean share of commits touching both files, among commits touching either, in the year before the base (history fetched from 2024-10-01)."]
    for name, m in res["checks"].items():
        lines.append(f"- {name}: near the comment {m['cochange_mean']['pos_near']} (n {m['cochange_mean']['pos_near_n']}), on negatives {m['cochange_mean']['neg']} (n {m['cochange_mean']['neg_n']}); within-PR location recall {m['within_pr_location_recall'][0]}/{m['within_pr_location_recall'][1]}")
    open("slop1c-results.md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
