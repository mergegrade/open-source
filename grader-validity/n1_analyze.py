"""N1 (N1-PREREGISTRATION.md, e9cf52e): count only criterion changes above V1's invariance noise.
Exploratory, on V2c's 143 pairs; no engine request.

    uv run -q --python 3.12 --with pandas --with numpy python3 n1_analyze.py   → results-n1.md, results-n1.json
"""
import json

import numpy as np

from dt_analyze import CRITERIA, jsonl, pair_table

SEED, BOOT = 20261226, 2000
LLM = CRITERIA[:8]


def thresholds():
    rows = [r for r in jsonl("scores.jsonl") if r["status"] == "scored"]
    orig = {r["id"]: r for r in rows if r["kind"] == "O" and r["rep"] == 0}
    var = [r for r in rows if r["kind"] in ("I1", "I2", "I3") and r["id"] in orig]
    t = {c: float(np.percentile([abs(r["criteria"][c] - orig[r["id"]]["criteria"][c]) for r in var], 95)) for c in CRITERIA}
    t["total"] = float(np.percentile([abs(r["score"] - orig[r["id"]]["score"]) for r in var], 95))
    return t, len(var)


def flags(df, t, crits):
    up = sum((df[f"current:{c}"].round(1) > t[c] + 1e-9).astype(int) for c in crits)
    down = sum((df[f"current:{c}"].round(1) < -t[c] - 1e-9).astype(int) for c in crits)
    return (up - down) >= 1


def share_diff(df, mask):
    m = mask.astype(float)
    return m[df["group"] == "refactor"].mean() - m[df["group"] == "control"].mean()


def boot(df, stat):
    commits = df["commit"].unique()
    by = {c: df.index[df["commit"] == c].to_numpy() for c in commits}
    rng = np.random.default_rng(SEED)
    out = [stat(df.loc[np.concatenate([by[c] for c in rng.choice(commits, len(commits))])].reset_index(drop=True)) for _ in range(BOOT)]
    return float(stat(df)), *map(float, np.percentile(out, [2.5, 97.5]))


def main():
    t, n_var = thresholds()
    scores = [{"set": "v2c", "key": r["key"], "side": side, "rubric": "current", "status": r[side]["status"], "score": r[side]["score"], "criteria": r[side]["criteria"]}
              for r in jsonl("v2c-scores.jsonl") for side in ["before", "after"]]
    df = pair_table("v2c-pairs.csv", scores, "v2c", ["current"])
    n1 = lambda d: share_diff(d, flags(d, t, CRITERIA))
    n1_llm = lambda d: share_diff(d, flags(d, t, LLM))
    b1 = lambda d: share_diff(d, d["current:total"].round(2) > 0)
    b2 = lambda d: share_diff(d, d["current:total"].round(2) > t["total"] + 1e-9)
    res = {"thresholds": t, "variants": n_var, "pairs": int(df["pair"].nunique()), "commits": int(df.loc[df["group"] == "refactor", "commit"].nunique())}
    for name, f in [("N1", n1), ("N1_llm", n1_llm), ("B1", b1), ("B2", b2)]:
        res[name] = boot(df, f)
    res["N1-B1"] = boot(df, lambda d: n1(d) - b1(d))
    res["N1-B2"] = boot(df, lambda d: n1(d) - b2(d))
    lo, hi = res["N1-B1"][1], res["N1-B1"][2]
    res["reading"] = "go to step 3 with N1" if lo > 0 else "drop N1" if hi < 0 or res["N1"][0] <= res["B1"][0] else "unclear (user decides)"
    per = {}
    for c in CRITERIA:
        g = {}
        for grp in ["refactor", "control"]:
            d = df[df["group"] == grp][f"current:{c}"].round(1)
            g[grp] = (float((d > t[c] + 1e-9).mean()), float((d < -t[c] - 1e-9).mean()))
        per[c] = g
    res["per_criterion"] = per

    p = lambda x: f"{x * 100:+.1f}"
    ci = lambda r: f"{p(r[0])} ({p(r[1])} to {p(r[2])})"
    md = ["# N1 results: criterion changes above the invariance noise (exploratory)", "",
          "As preregistered in `N1-PREREGISTRATION.md` (e9cf52e), run after DT's analysis was committed (c5fb3ab). "
          f"No engine request. Thresholds from {n_var} V1 invariance variants (95th percentile of |Δ| against the original); "
          f"V2c pairs {res['pairs']} (refactor commits {res['commits']}); bootstrap over refactor commits (2,000, seed {SEED}).", "",
          "## Thresholds (1–5 scale; total in points)", "",
          "| " + " | ".join(CRITERIA + ["total"]) + " |", "|" + "---|" * (len(CRITERIA) + 1),
          "| " + " | ".join(f"{t[c]:.2f}" for c in CRITERIA + ["total"]) + " |", "",
          "## Refactor share − control share (percentage points, 95% CI)", "",
          "| rule | difference |", "|---|---|",
          f"| **N1**: (criteria up − criteria down) ≥ 1, all ten | {ci(res['N1'])} |",
          f"| B1: total Δ > 0 (V2c primary) | {ci(res['B1'])} |",
          f"| B2: total Δ > {t['total']:.2f} | {ci(res['B2'])} |",
          f"| N1 − B1 (paired) | {ci(res['N1-B1'])} |",
          f"| N1 − B2 (paired) | {ci(res['N1-B2'])} |",
          f"| N1 on the eight LLM criteria (descriptive) | {ci(res['N1_llm'])} |", "",
          f"**Reading (preregistered): {res['reading']}.**", "",
          "## Per criterion (share counted up / down)", "",
          "| criterion | refactor up | refactor down | control up | control down |", "|---|---|---|---|---|",
          *[f"| {c} | {g['refactor'][0]:.1%} | {g['refactor'][1]:.1%} | {g['control'][0]:.1%} | {g['control'][1]:.1%} |" for c, g in per.items()], ""]
    text = "\n".join(md)
    open("results-n1.md", "w").write(text)
    json.dump(res, open("results-n1.json", "w"), indent=1)
    print(text)


if __name__ == "__main__":
    main()
