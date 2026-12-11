"""W6 (WEIGHTS-PREREGISTRATION.md): do criterion weights set from V6 beat the production weights on
data they were not set on?

    V4_LABELS=v4-labels-final.jsonl python weights_test.py v4                 → results-weights-v4.md
    python weights_test.py v3 <data-v3 dir>                                    → results-weights-v3.md (Mac: labels)
"""
import json
import sys

import numpy as np
import pandas as pd

CRITERIA = ["cohesion", "analysability", "naming", "error_handling", "types", "testability", "comments", "dead_code", "file_length", "unchecked_casts"]
LLM = CRITERIA[:8]
PRODUCTION = {"cohesion": 3, "analysability": 3, "naming": 2, "error_handling": 2, "types": 2, "testability": 2, "comments": 1, "dead_code": 1, "file_length": 1, "unchecked_casts": 1}
SEED, BOOT, MARGIN = 20261212, 2000, 0.02


def w6_weights(v6c_json="results-v6c.json"):
    """W6: each criterion's V6 all-pairs concordance minus 0.5, floored at 0 (results-v6c.json)."""
    res = json.load(open(v6c_json))
    return {c: max(0.0, res[f"single:{c}"]["all"]["concordance"]["concordance"] - 0.5) for c in CRITERIA}


def candidates():
    w6 = w6_weights()
    return {
        "W6": w6,  # primary
        "W6_llm": {c: (w6[c] if c in LLM else 0.0) for c in CRITERIA},
        "equal_llm": {c: float(c in LLM) for c in CRITERIA},
    }


def combine(crit: pd.DataFrame, weights: dict) -> pd.Series:
    """The engine's mapping: weighted mean of 1-5 criteria to 0-100."""
    total = sum(weights.values())
    mean = sum(crit[c] * (w / total) for c, w in weights.items() if w > 0)
    return (mean - 1) / 4 * 100


def criteria_frame(rows) -> pd.DataFrame:
    out = []
    for c in rows:
        c = c if isinstance(c, dict) else {}
        out.append({k: float(c[k]["score"] if isinstance(c.get(k), dict) else c.get(k, np.nan)) for k in CRITERIA})
    return pd.DataFrame(out)


def compare(lo, hi):
    if lo > 0:
        return "better"
    if hi < 0:
        return "worse"
    if -MARGIN <= lo and hi <= MARGIN:
        return "same"
    return "inconclusive"


def v4(md_out="results-weights-v4.md"):
    import os

    from mi_v4 import pr_counts
    from v4_analyze import clogit, file_table, jsonl, or_ci, within_pr_concordance

    files = pd.read_csv("v4-files.csv")
    comments = pd.DataFrame(jsonl("v4-comments.jsonl"))
    labels = pd.DataFrame(jsonl(os.environ.get("V4_LABELS", "v4-labels.jsonl"))).drop_duplicates("id")
    scores = pd.DataFrame(jsonl("v4-scores.jsonl")).drop_duplicates("key").reset_index(drop=True)
    crit = criteria_frame(scores["criteria"].tolist())
    cands = candidates()
    scores["production"] = combine(crit, PRODUCTION).to_numpy()
    for name, w in cands.items():
        scores[name] = combine(crit, w).to_numpy()
    df = file_table(files, comments, labels, scores)
    for col in ["production", *cands]:
        df[col] = df["key"].map(scores.set_index("key")[col])
    df = df.dropna(subset=["production", *cands]).reset_index(drop=True)
    df["log_lines"], df["log_changed"] = np.log(df["lines"]), np.log1p(df["changed"])
    check = float(np.abs(df["production"] - df["score"]).max())
    rows = []
    for name in ["production", *cands]:
        c = within_pr_concordance(df, name)
        o = or_ci(clogit(df.assign(x10=df[name] / 10), ["x10", "log_lines", "log_changed"]), "x10")
        line = f"| {name} | {c:.3f} | {o[0]:.3f} ({o[1]:.3f}–{o[2]:.3f}) |"
        if name != "production":
            lo, hi = diff_ci(df, pr_counts, name)
            line += f" {c - within_pr_concordance(df, 'production'):+.3f} ({lo:+.3f} to {hi:+.3f}) | {compare(lo, hi)} |"
        else:
            line += " — | — |"
        rows.append(line)
    w6 = cands["W6"]
    share = {c: w6[c] / sum(w6.values()) for c in CRITERIA}
    md = [
        "# W6 on V4: V6-set criterion weights vs production weights",
        "",
        f"Informative PRs {df['pr_key'].nunique()}, files {len(df)}. Production score recomputed from stored criteria: max difference from the stored score {check:.2f} points.",
        "",
        "Flagged file lower = concordance. OR per 10 points from flagged ~ score/10 + log(lines) + log1p(changed), conditional on PR.",
        "",
        "| weights | within-PR concordance | OR per 10 pts (95% CI) | minus production (95% CI) | reading |",
        "|---|---|---|---|---|",
        *rows,
        "",
        "W6 shares: " + ", ".join(f"{c} {share[c]:.1%}" for c in CRITERIA) + ".",
        "",
        "Primary: W6. Others descriptive (no verdict).",
        "",
    ]
    text = "\n".join(md)
    open(md_out, "w").write(text)
    print(text)


def diff_ci(df, pr_counts, col):
    ci, ct = pr_counts(df, col), pr_counts(df, "production")
    keys = list(ci)
    # pr_counts counts "flagged lower" as good; same orientation for both columns.
    gi = np.array([ci[k][0] for k in keys]); gt = np.array([ct[k][0] for k in keys]); n = np.array([ci[k][1] for k in keys])
    idx = np.random.default_rng(SEED).integers(0, len(keys), (BOOT, len(keys)))
    diffs = gi[idx].sum(1) / n[idx].sum(1) - gt[idx].sum(1) / n[idx].sum(1)
    return np.percentile(diffs, [2.5, 97.5])


def v3(data_dir, md_out="results-weights-v3.md"):
    from mi_index import concordance_within, size_quartile

    rows = [r for r in (json.loads(l) for l in open("v3-scores.jsonl") if l.strip()) if r.get("status") == "scored"]
    df = pd.DataFrame({"file": [r["file"] for r in rows], "project": [r["project"] for r in rows], "lines": [r["lines"] for r in rows]})
    df = pd.concat([df, criteria_frame([r["criteria"] for r in rows])], axis=1)
    labels = pd.read_csv(f"{data_dir}/v3-labels.csv", dtype={"file": str})  # never printed
    df = df.merge(labels[["file", "expert"]], on="file", how="inner").dropna(subset=["expert", *CRITERIA]).reset_index(drop=True)
    full = df[CRITERIA]
    cands = candidates()
    df["production"] = combine(full, PRODUCTION).to_numpy()
    for name, w in cands.items():
        df[name] = combine(full, w).to_numpy()
    df["size_q"] = size_quartile(df)
    rows, rng = [], np.random.default_rng(SEED)
    groups = ["project", "size_q"]
    base = concordance_within(df, "production", groups)
    for name in ["production", *cands]:
        g, t = concordance_within(df, name, groups)
        line = f"| {name} | {g / t:.3f} |"
        if name != "production":
            diffs = []
            for _ in range(BOOT):
                s = df.groupby("project", group_keys=False).apply(lambda x: x.sample(len(x), replace=True, random_state=int(rng.integers(1 << 31))))
                a, b = concordance_within(s, name, groups), concordance_within(s, "production", groups)
                diffs.append(a[0] / a[1] - b[0] / b[1])
            lo, hi = np.percentile(diffs, [2.5, 97.5])
            line += f" {g / t - base[0] / base[1]:+.3f} ({lo:+.3f} to {hi:+.3f}) |"
        else:
            line += " — |"
        rows.append(line)
    md = ["# W6 on V3: V6-set criterion weights vs production weights (Java experts)", "",
          "Same-size concordance (expert-better file scores higher; pairs within project and lines quartile).", "",
          "| weights | concordance | minus production (95% CI) |", "|---|---|---|", *rows, ""]
    text = "\n".join(md)
    open(md_out, "w").write(text)
    print(text)


if __name__ == "__main__":
    if sys.argv[1] == "v4":
        v4()
    else:
        v3(sys.argv[2])
