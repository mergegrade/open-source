"""V3 analysis (V3-PREREGISTRATION.md): does the score agree with experts beyond file size?

Input v3-data.csv: file, project, lines, expert (ordered integer, higher = more maintainable),
score (MergeGrade total), llm (mean of the 8 LLM criteria). Output results-v3.md.
    python v3_analyze.py [v3-data.csv]
"""
import sys

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.miscmodels.ordinal_model import OrderedModel

SEED = 20261209
BOOT = 1000


def ordinal_lr(df, col):
    """LR test of adding `col` to expert ~ log(lines); returns (coef, p)."""
    y = pd.Categorical(df["expert"], ordered=True)
    base = OrderedModel(y, np.log(df[["lines"]]), distr="logit").fit(method="bfgs", disp=False, maxiter=2000)
    x = pd.DataFrame({"log_lines": np.log(df["lines"]), col: df[col]})
    full = OrderedModel(y, x, distr="logit").fit(method="bfgs", disp=False, maxiter=2000)
    lr = 2 * (full.llf - base.llf)
    return float(full.params[col]), float(stats.chi2.sf(lr, 1))


def concordance(df, col):
    """Within each lines quartile, share of file pairs with different expert levels in which the
    file experts rate higher also scores higher (score ties count one half)."""
    q = pd.qcut(df["lines"].rank(method="first"), 4, labels=False)
    good = total = 0.0
    for _, g in df.groupby(q):
        e, s = g["expert"].to_numpy(), g[col].to_numpy()
        de = np.sign(e[:, None] - e[None, :])
        ds = np.sign(s[:, None] - s[None, :])
        mask = np.triu(de != 0, 1)
        total += mask.sum()
        good += ((de == ds) & mask).sum() + 0.5 * ((ds == 0) & mask).sum()
    return good / total if total else float("nan")


def boot_ci(df, col, rng):
    vals = [concordance(df.iloc[rng.integers(0, len(df), len(df))].reset_index(drop=True), col) for _ in range(BOOT)]
    return np.nanpercentile(vals, [2.5, 97.5])


def auc(score_low, is_low):
    """AUC of a 'higher = worse' score for the low-maintainability class (Mann-Whitney)."""
    pos, neg = score_low[is_low], score_low[~is_low]
    u = stats.mannwhitneyu(pos, neg, alternative="two-sided").statistic
    return u / (len(pos) * len(neg))


def verdict(p, coef, conc):
    if p < 0.01 and coef > 0 and conc >= 0.65:
        return "pass"
    return "not shown"


def main(path):
    out = "results-v3.md"
    df = pd.read_csv(path)
    df = df[df["score"].notna()].reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    coef, p = ordinal_lr(df, "score")
    conc = concordance(df, "score")
    lo, hi = boot_ci(df, "score", rng)
    lcoef, lp = ordinal_lr(df, "llm")
    lconc = concordance(df, "llm")
    is_low = (df["expert"] < df["expert"].median()).to_numpy()
    rho = stats.spearmanr(df["score"], df["expert"]).statistic
    lines_rho = stats.spearmanr(df["lines"], df["expert"]).statistic
    md = [
        "# V3 results: expert maintainability ratings (Schnappinger et al. 2020, Java)",
        "",
        f"Files scored: {len(df)}; expert levels {sorted(df['expert'].unique().tolist())}.",
        "",
        "## Primary",
        "",
        f"- Ordinal logistic, expert ~ log(lines) + score: score coefficient {coef:.3f} per point, LR p = {p:.2g}.",
        f"- Same-size concordance (within lines quartiles): {conc:.3f} (95% CI {lo:.3f} to {hi:.3f}, bootstrap over files, {BOOT}).",
        f"- **Verdict: {verdict(p, coef, conc)}** (pass: p < .01 with a positive coefficient, and concordance ≥ 0.65).",
        "",
        "## Secondary",
        "",
        f"- LLM criteria only: coefficient {lcoef:.3f}, LR p = {lp:.2g}; concordance {lconc:.3f}.",
        f"- Spearman with experts: score {rho:.3f}, lines {lines_rho:.3f}.",
        f"- AUC for below-median expert rating ({int(is_low.sum())} files): score {auc(-df['score'].to_numpy(), is_low):.3f}, "
        f"lines {auc(df['lines'].to_numpy(), is_low):.3f}, 275-line rule {auc((df['lines'] > 275).astype(float).to_numpy(), is_low):.3f}.",
        "",
        "| project | files | Spearman score–expert |",
        "|---|---|---|",
        *[f"| {k} | {len(g)} | {stats.spearmanr(g['score'], g['expert']).statistic:.3f} |" for k, g in df.groupby("project")],
        "",
    ]
    text = "\n".join(md)
    with open(out, "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data-v3/v3-data.csv")
