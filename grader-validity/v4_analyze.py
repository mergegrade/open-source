"""V4 analysis (V4-PREREGISTRATION.md): do files that reviewers flag for maintainability score
lower than files in the same PR that got no review comment at all, beyond size?

Inputs: v4-files.csv, v4-comments.jsonl, v4-labels.jsonl, v4-scores.jsonl. Output results-v4.md.
    python v4_analyze.py
"""
import os
import json

import numpy as np
import pandas as pd
from statsmodels.discrete.conditional_models import ConditionalLogit

MIN_PRS = 100


def jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def file_table(files, comments, labels, scores):
    """One row per scored file with flagged (1), clean (0) or neither (dropped)."""
    files = files.copy()
    files["key"] = files["repo"] + "#" + files["pr"].astype(str) + ":" + files["path"]
    files["pr_key"] = files["repo"] + "#" + files["pr"].astype(str)
    files = files.drop_duplicates("key")  # the miner kept a few files twice
    comments = comments.copy()
    comments["key"] = comments["repo"] + "#" + comments["pr"].astype(str) + ":" + comments["path"]
    lab = dict(zip(labels["id"].astype(str), labels["label"]))
    comments["label"] = comments["id"].astype(str).map(lab)
    any_comment = set(comments["key"])
    flagged = set(comments.loc[(comments["reply"] == 0) & (comments["label"] == "M"), "key"])
    files["group"] = np.where(files["key"].isin(flagged), 1, np.where(~files["key"].isin(any_comment), 0, -1))
    s = scores[scores["status"] == "scored"].drop_duplicates("key").set_index("key")
    files = files[files["key"].isin(s.index) & (files["group"] >= 0)].copy()
    files["score"] = files["key"].map(s["score"])
    files["llm"] = files["key"].map(s["llm"])
    files["lines"] = files["key"].map(s["lines"])
    files["changed"] = files["additions"] + files["deletions"]
    files["python"] = files["path"].str.endswith(".py").astype(int)
    # Only PRs with at least one flagged and one clean file inform a within-PR comparison.
    g = files.groupby("pr_key")["group"]
    informative = g.transform("min").eq(0) & g.transform("max").eq(1)
    return files[informative].reset_index(drop=True)


def clogit(df, cols):
    x = df[cols].copy()
    res = ConditionalLogit(df["group"], x, groups=df["pr_key"]).fit(disp=False)
    return res


def or_ci(res, name, scale=1.0):
    b, se = res.params[name], res.bse[name]
    return np.exp(b * scale), np.exp((b - 1.96 * se) * scale), np.exp((b + 1.96 * se) * scale), res.pvalues[name]


def within_pr_concordance(df, col):
    """Share of (flagged, clean) pairs in the same PR where the flagged file scores lower (ties 1/2)."""
    good = total = 0.0
    for _, g in df.groupby("pr_key"):
        f, c = g.loc[g["group"] == 1, col].to_numpy(), g.loc[g["group"] == 0, col].to_numpy()
        d = f[:, None] - c[None, :]
        good += (d < 0).sum() + 0.5 * (d == 0).sum()
        total += d.size
    return good / total


def verdict(n_prs, or_, lo, hi):
    if n_prs < MIN_PRS:
        return f"no verdict (only {n_prs} informative PRs, below {MIN_PRS})"
    if or_ <= 0.80 and hi < 1:
        return "pass"
    if lo >= 0.90 and hi <= 1.11:
        return "no effect"
    return "inconclusive"


def main():
    files = pd.read_csv("v4-files.csv")
    comments = pd.DataFrame(jsonl("v4-comments.jsonl"))
    labels = pd.DataFrame(jsonl(os.environ.get("V4_LABELS", "v4-labels.jsonl"))).drop_duplicates("id")
    scores = pd.DataFrame(jsonl("v4-scores.jsonl"))
    df = file_table(files, comments, labels, scores)
    df["score10"] = df["score"] / 10
    df["log_lines"] = np.log(df["lines"])
    df["log_changed"] = np.log1p(df["changed"])
    n_prs = df["pr_key"].nunique()
    main_res = clogit(df, ["score10", "log_lines", "log_changed"])
    o, lo, hi, p = or_ci(main_res, "score10")
    nosize = or_ci(clogit(df, ["score10"]), "score10")
    llm = or_ci(clogit(df, ["llm", "log_lines", "log_changed"]), "llm")
    size_only = or_ci(main_res, "log_lines")
    langs = []
    for name, sub in [("JS/TS", df[df["python"] == 0]), ("Python", df[df["python"] == 1])]:
        sub = sub[sub.groupby("pr_key")["group"].transform("min").eq(0) & sub.groupby("pr_key")["group"].transform("max").eq(1)]
        if sub["pr_key"].nunique() >= 20:
            r = or_ci(clogit(sub, ["score10", "log_lines", "log_changed"]), "score10")
            langs.append(f"| {name} | {sub['pr_key'].nunique()} | {r[0]:.3f} ({r[1]:.3f}–{r[2]:.3f}) |")
        else:
            langs.append(f"| {name} | {sub['pr_key'].nunique()} | too few |")
    md = [
        "# V4 results: files reviewers flag for maintainability",
        "",
        f"Informative PRs (≥1 flagged and ≥1 clean scored file): {n_prs}; files: {len(df)} (flagged {int((df['group'] == 1).sum())}, clean {int((df['group'] == 0).sum())}).",
        "",
        "## Primary",
        "",
        f"- Conditional logistic (strata = PR), flagged ~ score/10 + log(lines) + log(1 + changed lines): OR per 10 points {o:.3f} (95% CI {lo:.3f} to {hi:.3f}), p = {p:.2g}.",
        f"- **Verdict: {verdict(n_prs, o, lo, hi)}** (pass: OR ≤ 0.80 and upper bound < 1; no effect: CI within 0.90–1.11; needs ≥ {MIN_PRS} informative PRs).",
        "",
        "## Secondary",
        "",
        f"- Without size terms: OR per 10 points {nosize[0]:.3f} ({nosize[1]:.3f}–{nosize[2]:.3f}).",
        f"- Mean of the 8 LLM criteria instead of the total: OR per 1 point {llm[0]:.3f} ({llm[1]:.3f}–{llm[2]:.3f}).",
        f"- log(lines) in the primary model: OR {size_only[0]:.3f} ({size_only[1]:.3f}–{size_only[2]:.3f}).",
        f"- Within-PR concordance (flagged file scores lower than a clean file of the same PR): {within_pr_concordance(df, 'score'):.3f}.",
        "",
        "| language | informative PRs | OR per 10 points (95% CI) |",
        "|---|---|---|",
        *langs,
        "",
    ]
    text = "\n".join(md)
    with open("results-v4.md", "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
