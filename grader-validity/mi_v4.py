"""MI-1 on V4 (MI-PREREGISTRATION.md): does the frozen index separate reviewer-flagged files from
clean files of the same PR better than the current total?

Inputs: the V4 files plus mi-weights.json. Output results-mi-v4.md.
    python mi_v4.py
"""
import numpy as np
import pandas as pd

from mi_index import criteria_frame, index, load_weights
from v4_analyze import clogit, file_table, jsonl, or_ci, verdict, within_pr_concordance

SEED = 20261211
BOOT = 2000
MARGIN = 0.02


def add_index(scores, weights):
    scores = scores.copy()
    crit = criteria_frame(scores["criteria"].tolist())
    scores["index"] = index(crit, weights).to_numpy()
    return scores


def pr_counts(df, col):
    """Per PR: (flagged lower count, ties, pairs) for within-PR concordance."""
    out = {}
    for k, g in df.groupby("pr_key"):
        f, c = g.loc[g["group"] == 1, col].to_numpy(), g.loc[g["group"] == 0, col].to_numpy()
        d = f[:, None] - c[None, :]
        out[k] = ((d < 0).sum() + 0.5 * (d == 0).sum(), d.size)
    return out


def concordance_diff_ci(df, rng):
    """Paired bootstrap over PRs of within-PR concordance (index) - (total)."""
    ci, ct = pr_counts(df, "index"), pr_counts(df, "score")
    keys = list(ci)
    gi = np.array([ci[k][0] for k in keys]); gt = np.array([ct[k][0] for k in keys]); n = np.array([ci[k][1] for k in keys])
    idx = rng.integers(0, len(keys), (BOOT, len(keys)))
    diffs = gi[idx].sum(1) / n[idx].sum(1) - gt[idx].sum(1) / n[idx].sum(1)
    return np.percentile(diffs, [2.5, 97.5])


def compare(lo, hi):
    if lo > 0:
        return "index better"
    if hi < 0:
        return "index worse"
    if -MARGIN <= lo and hi <= MARGIN:
        return "same"
    return "inconclusive"


def main():
    weights = load_weights()
    files = pd.read_csv("v4-files.csv")
    comments = pd.DataFrame(jsonl("v4-comments.jsonl"))
    labels = pd.DataFrame(jsonl("v4-labels.jsonl"))
    scores = add_index(pd.DataFrame(jsonl("v4-scores.jsonl")), weights)
    df = file_table(files, comments, labels, scores)
    df["index"] = df["key"].map(scores.set_index("key")["index"])
    df = df.dropna(subset=["index"]).reset_index(drop=True)
    df["log_lines"], df["log_changed"] = np.log(df["lines"]), np.log1p(df["changed"])
    df["index10"], df["score10"] = df["index"] / 10, df["score"] / 10
    n_prs = df["pr_key"].nunique()
    oi = or_ci(clogit(df, ["index10", "log_lines", "log_changed"]), "index10")
    ot = or_ci(clogit(df, ["score10", "log_lines", "log_changed"]), "score10")
    ci, ct = within_pr_concordance(df, "index"), within_pr_concordance(df, "score")
    lo, hi = concordance_diff_ci(df, np.random.default_rng(SEED))
    md = [
        "# MI-1 on V4: reviewer-flagged files vs clean files of the same PR",
        "",
        f"Informative PRs: {n_prs}; files {len(df)}. Weights from `mi-weights.json` (frozen before V4 labels and scores).",
        "",
        "## Primary: index vs current total",
        "",
        f"- Within-PR concordance (flagged file lower): index {ci:.3f}, total {ct:.3f}; difference {ci - ct:+.3f} (95% CI {lo:+.3f} to {hi:+.3f}, paired bootstrap over PRs).",
        f"- **Verdict: {compare(lo, hi)}** (better: lower bound > 0; worse: upper bound < 0; same: CI within ±{MARGIN}).",
        "",
        "## Index on V4's own rule",
        "",
        f"- flagged ~ index/10 + log(lines) + log(1 + changed): OR per 10 points {oi[0]:.3f} ({oi[1]:.3f}–{oi[2]:.3f}) → {verdict(n_prs, *oi[:3])}.",
        f"- Same model with the total: OR {ot[0]:.3f} ({ot[1]:.3f}–{ot[2]:.3f}) → {verdict(n_prs, *ot[:3])}.",
        "",
    ]
    text = "\n".join(md)
    with open("results-mi-v4.md", "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
