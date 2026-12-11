"""J1 analysis (JAVA-PREREGISTRATION.md): is the Java wording at least as good as V3's request?

Input j1-data.csv (j1-join.mjs): file, project, lines, expert, score and llm (J1, Java wording),
base_score and base_llm (the V3 request), and J1 and baseline values of types, error_handling,
testability and unchecked_casts. Files scored by both are compared. Output results-j1.md.
    python j1_analyze.py [data-v3/j1-data.csv]
"""
import sys

import numpy as np
import pandas as pd
from scipy import stats

from v3_analyze import concordance, ordinal_lr

SEED = 20261211
BOOT = 1000
MARGIN = -0.05
REWORDED = ["types", "error_handling", "testability"]


def paired_difference(df, col, base_col, rng, boot=BOOT):
    """Concordance of `col` minus that of `base_col`, and the 95% bootstrap CI over files, both
    computed on the same resample each time."""
    point = concordance(df, col) - concordance(df, base_col)
    diffs = []
    for _ in range(boot):
        s = df.iloc[rng.integers(0, len(df), len(df))].reset_index(drop=True)
        diffs.append(concordance(s, col) - concordance(s, base_col))
    lo, hi = np.nanpercentile(diffs, [2.5, 97.5])
    return point, float(lo), float(hi)


def concordance_ci(df, col, rng, boot=BOOT):
    vals = [concordance(df.iloc[rng.integers(0, len(df), len(df))].reset_index(drop=True), col) for _ in range(boot)]
    lo, hi = np.nanpercentile(vals, [2.5, 97.5])
    return float(lo), float(hi)


def verdict(p, coef, conc, diff_lo):
    """Pass: positive score coefficient with p < .01, concordance >= 0.65, and the paired
    difference's CI lower bound above the margin."""
    return "pass" if p < 0.01 and coef > 0 and conc >= 0.65 and diff_lo > MARGIN else "not shown"


def spearman(a, b):
    return float(stats.spearmanr(a, b).statistic)


def main(path):
    df = pd.read_csv(path)
    total = len(df)
    df = df[df["score"].notna() & df["base_score"].notna()].reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    coef, p = ordinal_lr(df, "score")
    conc = concordance(df, "score")
    lo, hi = concordance_ci(df, "score", rng)
    base_conc = concordance(df, "base_score")
    diff, dlo, dhi = paired_difference(df, "score", "base_score", rng)
    ldiff, ldlo, ldhi = paired_difference(df, "llm", "base_llm", rng)
    v = verdict(p, coef, conc, dlo)
    casts = df[df["unchecked_casts"] < 5]
    md = [
        "# J1 results: Java wording vs the V3 request, same 304 expert-rated files",
        "",
        f"Files compared: {len(df)} of {total} (scored by both).",
        "",
        "## Primary",
        "",
        f"- Ordinal logistic, expert ~ log(lines) + J1 score: coefficient {coef:.3f} per point, LR p = {p:.2g}.",
        f"- Same-size concordance, J1: {conc:.3f} (95% CI {lo:.3f} to {hi:.3f}); baseline (V3 request): {base_conc:.3f}.",
        f"- Paired difference J1 − baseline: {diff:+.3f} (95% CI {dlo:+.3f} to {dhi:+.3f}, bootstrap over files, {BOOT}).",
        f"- **Verdict: {v}** (pass: p < .01 with a positive coefficient, concordance ≥ 0.65, CI lower bound > {MARGIN}).",
        "",
        "## Secondary (no verdict)",
        "",
        f"- Difference CI above 0: {'yes' if dlo > 0 else 'no'} (not a claim of improvement).",
        f"- Mean of the 8 LLM criteria: difference {ldiff:+.3f} (95% CI {ldlo:+.3f} to {ldhi:+.3f}).",
        f"- Files with a Java cast match (unchecked_casts < 5): {len(casts)}.",
        "",
        "| criterion | mean J1 | mean baseline | Spearman J1–expert | Spearman baseline–expert |",
        "|---|---|---|---|---|",
        *[
            f"| {c} | {df[c].mean():.2f} | {df['base_' + c].mean():.2f} | {spearman(df[c], df['expert']):.3f} | {spearman(df['base_' + c], df['expert']):.3f} |"
            for c in REWORDED
        ],
        "",
        "| project | files | Spearman J1–expert | Spearman baseline–expert |",
        "|---|---|---|---|",
        *[f"| {k} | {len(g)} | {spearman(g['score'], g['expert']):.3f} | {spearman(g['base_score'], g['expert']):.3f} |" for k, g in df.groupby("project")],
        "",
    ]
    text = "\n".join(md)
    with open("results-j1.md", "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data-v3/j1-data.csv")
