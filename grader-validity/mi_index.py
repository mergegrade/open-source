"""MergeGrade maintainability index MI-1 (MI-PREREGISTRATION.md): fit and apply.

The index is a weighted mean of the 8 LLM criteria (each 0-5) scaled to 0-100. Weights come from
an ordinal logistic model of expert maintainability ~ log(lines) + criteria on V3, so they show
what each criterion adds beyond file size. Negative weights are removed one at a time (the most
negative first) and the model refit, so the index never rewards a worse criterion score.
"""
import json

import numpy as np
import pandas as pd
from statsmodels.miscmodels.ordinal_model import OrderedModel

CRITERIA = ["cohesion", "analysability", "naming", "error_handling", "types", "testability", "comments", "dead_code"]
VERSION = "MI-1"
# Amendment 1 (2026-12-10, before V4 labels and scores): two fixed-weight indexes picked after the
# V3 overfitting check (results-mi-overfit.md). Not fitted; tested on V4 next to MI-1.
MI2 = {
    "MI-2a": {k: float(k == "analysability") for k in CRITERIA},
    "MI-2b": {k: float(k in ("analysability", "comments")) for k in CRITERIA},
}


def criteria_frame(rows):
    """Criteria scores (0-5) as columns from score records whose `criteria` maps name -> number or {score}."""
    out = []
    for c in rows:
        c = c if isinstance(c, dict) else {}  # unscored rows carry NaN, not a dict
        out.append({k: float(c[k]["score"] if isinstance(c.get(k), dict) else c.get(k, np.nan)) for k in CRITERIA})
    return pd.DataFrame(out)


def fit_weights(df, criteria=CRITERIA):
    """Non-negative criterion weights from expert ~ log(lines) + criteria (ordinal logit)."""
    keep = list(criteria)
    y = pd.Categorical(df["expert"], ordered=True)
    while keep:
        x = pd.DataFrame({"log_lines": np.log(df["lines"].to_numpy(float))})
        for k in keep:
            x[k] = df[k].to_numpy(float)
        res = OrderedModel(y, x, distr="logit").fit(method="bfgs", disp=False, maxiter=5000)
        w = {k: float(res.params[k]) for k in keep}
        worst = min(w, key=w.get)
        if w[worst] >= 0:
            return {k: w.get(k, 0.0) for k in criteria}
        keep.remove(worst)
    return {k: 0.0 for k in criteria}


def index(df, weights):
    """0-100 index: weighted mean of criteria (weights normalised to sum 1) times 20."""
    total = sum(weights.values())
    if total <= 0:
        return pd.Series(np.nan, index=df.index)
    return sum(df[k] * (w / total) for k, w in weights.items()) * 20


def concordance_within(df, col, groups):
    """Within each group, share of file pairs with different expert levels where the file experts
    rate higher also has the higher `col` (ties one half). Returns (good, total)."""
    good = total = 0.0
    for _, g in df.groupby(groups):
        e, s = g["expert"].to_numpy(), g[col].to_numpy()
        de = np.sign(e[:, None] - e[None, :])
        ds = np.sign(s[:, None] - s[None, :])
        mask = np.triu(de != 0, 1)
        total += mask.sum()
        good += ((de == ds) & mask).sum() + 0.5 * ((ds == 0) & mask).sum()
    return good, total


def size_quartile(df):
    return pd.qcut(df["lines"].rank(method="first"), 4, labels=False)


def lopo(df, cols):
    """Leave-one-project-out: weights fit on the other projects, index scored on the held-out one;
    same-size concordance inside each held-out project (lines quartiles within it), pooled over
    projects by pair count. Also returns the fixed comparators in `cols` on the same pairs."""
    per = []
    sums = {c: [0.0, 0.0] for c in ["index", *cols]}
    for p in sorted(df["project"].unique()):
        train, test = df[df["project"] != p], df[df["project"] == p].copy()
        test["index"] = index(test, fit_weights(train))
        q = size_quartile(test)
        row = {"project": p, "files": len(test)}
        for c in ["index", *cols]:
            g, t = concordance_within(test, c, q)
            sums[c][0] += g
            sums[c][1] += t
            row[c] = g / t if t else float("nan")
        per.append(row)
    pooled = {c: g / t if t else float("nan") for c, (g, t) in sums.items()}
    return pooled, pd.DataFrame(per)


def weights_file(weights, n, note):
    return {"version": VERSION, "criteria": CRITERIA, "weights": weights, "normalised": {k: (w / sum(weights.values()) if sum(weights.values()) else 0) for k, w in weights.items()}, "scale": "0-100 = 20 x weighted mean of criteria (0-5)", "trained_on": f"V3 Schnappinger MainData Java, {n} files", "note": note}


def load_weights(path="mi-weights.json"):
    with open(path) as f:
        return json.load(f)["weights"]
