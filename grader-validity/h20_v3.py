"""H20 V3 part (h20-PREREGISTRATION.md), run on the Mac: does cognitive complexity predict expert
maintainability ratings beyond the score and size?

    python h20_v3.py data-v3      # needs h20-v3-cc.csv from h20-java.mjs
Reads data-v3/v3-data.csv (labels stay there and are never printed per file) and writes
results-h20-v3.md with model coefficients and counts only.
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.miscmodels.ordinal_model import OrderedModel

from v3_analyze import concordance

ALPHA = 0.01
BASE = ["log_lines", "score"]


def fit(df, cols):
    y = pd.Categorical(df["expert"], ordered=True)
    return OrderedModel(y, df[cols], distr="logit").fit(method="bfgs", disp=False, maxiter=4000)


def lr_test(df, term, score_col="score"):
    """Ordinal logit LR test of log(1 + term) added to expert ~ log(lines) + score."""
    d = df.copy()
    d["score"] = d[score_col]
    d["x"] = np.log1p(d[term])
    base, full = fit(d, BASE), fit(d, BASE + ["x"])
    lr = 2 * (full.llf - base.llf)
    b, se = float(full.params["x"]), float(full.bse["x"])
    return {"coef": b, "lo": b - 1.96 * se, "hi": b + 1.96 * se, "p": float(stats.chi2.sf(lr, 1)),
            "score_coef": float(full.params["score"]), "score_p": float(full.pvalues["score"])}


def fmt(r):
    return (f"coefficient {r['coef']:.3f} per log-unit (95% CI {r['lo']:.3f} to {r['hi']:.3f}), LR p = {r['p']:.2g}; "
            f"score coefficient with it {r['score_coef']:.3f} (p {r['score_p']:.2g})")


def main(data):
    df = pd.read_csv(f"{data}/v3-data.csv")
    cc = pd.read_csv("h20-v3-cc.csv")
    status = cc["status"].value_counts().to_dict()
    df = df[df["score"].notna()].merge(cc[cc["status"] == "ok"], on="file").reset_index(drop=True)
    df["log_lines"] = np.log(df["lines"])
    with open("v3-recheck-scores.jsonl") as f:
        rech = {r["file"]: r["score"] for r in map(json.loads, f) if r.get("status") == "scored"}
    df["score_recheck"] = df["file"].map(rech)
    main_r = lr_test(df, "cc_max")
    ok = main_r["p"] < ALPHA and main_r["coef"] < 0
    rd = df[df["score_recheck"].notna()]
    d = df.assign(neg=-df["cc_max"])
    md = [
        "# H20 results, V3 part: cognitive complexity and expert ratings (Java)",
        "",
        f"PMD status: {status}. Files in the model: {len(df)}.",
        "",
        "## Primary",
        "",
        f"- expert ~ log(lines) + score + log(1 + cc_max), ordinal logit: {fmt(main_r)}.",
        f"- **V3 criterion: {'criterion met' if ok else 'criterion not met'}** (p < .01 and negative).",
        "",
        "## Secondary (no verdict)",
        "",
        *[f"- log(1 + {t}) instead: {fmt(lr_test(df, t))}." for t in ["cc_excess", "cc_total"]],
        f"- Current-engine scores ({len(rd)} files): {fmt(lr_test(rd, 'cc_max', 'score_recheck'))}.",
        f"- Same-size concordance of −cc_max: {concordance(d, 'neg'):.3f}; score: {concordance(df, 'score'):.3f}.",
        f"- Spearman cc_max with score {stats.spearmanr(df['cc_max'], df['score']).statistic:.3f}, with lines {stats.spearmanr(df['cc_max'], df['lines']).statistic:.3f}; median cc_max {df['cc_max'].median():.0f}.",
        "",
    ]
    text = "\n".join(md)
    with open("results-h20-v3.md", "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data-v3")
