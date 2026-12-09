"""MI-1 overfitting checks on V3 (exploratory; the frozen weights in mi-weights.json do not change).

1. Optimism: in-sample minus leave-one-project-out (LOPO) concordance, index vs total.
2. Fold stability: weight shares fitted without each project.
3. Bootstrap stability: weight shares over resamples of all files (how often each is non-zero).
4. Gain CI: LOPO concordance of index minus total, files resampled within project with the
   out-of-fold index values held fixed.
5. Simpler indexes under LOPO: analysability only; analysability + comments, equal weights.
Prints no label values. Output results-mi-overfit.md.
    python mi_overfit.py [data-v3]
"""
import sys

import numpy as np
import pandas as pd

from mi_fit import load
from mi_index import CRITERIA, concordance_within, fit_weights, index, size_quartile

SEED = 20261212
BOOT_W = 200
BOOT_GAIN = 2000


def shares(w):
    t = sum(w.values())
    return {k: (v / t if t else 0.0) for k, v in w.items()}


def oof(df, fitter):
    """Out-of-fold values: each project scored with weights fitted on the others."""
    out = pd.Series(np.nan, index=df.index)
    folds = {}
    for p in sorted(df["project"].unique()):
        tr = df["project"] != p
        w = fitter(df[tr])
        folds[p] = w
        out[~tr] = index(df[~tr], w)
    return out, folds


def pair_counts(df, col):
    """Per project, per file-pair-eligible: (good, total) inside lines quartiles of that project."""
    res = {}
    for p, g in df.groupby("project"):
        res[p] = concordance_within(g, col, size_quartile(g))
    return res


def pooled(df, col):
    c = pair_counts(df, col)
    return sum(v[0] for v in c.values()) / sum(v[1] for v in c.values())


def fixed(weights):
    return lambda _df: weights


def main(data_dir):
    df = load(data_dir)
    rng = np.random.default_rng(SEED)
    full_w = fit_weights(df)
    df["insample"] = index(df, full_w)
    df["oof"], folds = oof(df, fit_weights)
    df["a_only"], _ = oof(df, fixed({k: float(k == "analysability") for k in CRITERIA}))
    df["a_c"], _ = oof(df, fixed({k: float(k in ("analysability", "comments")) for k in CRITERIA}))
    conc = {c: pooled(df, c) for c in ["insample", "oof", "score", "llm", "a_only", "a_c"]}
    # Gain CI: resample files within each project, out-of-fold values fixed.
    gains = []
    groups = [g.index.to_numpy() for _, g in df.groupby("project")]
    for _ in range(BOOT_GAIN):
        idx = np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])
        b = df.loc[idx].reset_index(drop=True)
        gains.append(pooled(b, "oof") - pooled(b, "score"))
    glo, ghi = np.percentile(gains, [2.5, 97.5])
    # Bootstrap weight stability on all files.
    boot = []
    for _ in range(BOOT_W):
        b = df.loc[rng.integers(0, len(df), len(df))].reset_index(drop=True)
        boot.append(shares(fit_weights(b)))
    bs = pd.DataFrame(boot)
    fs = pd.DataFrame({p: shares(w) for p, w in folds.items()}).T
    full = shares(full_w)
    md = [
        "# MI-1 overfitting checks on V3 (exploratory)",
        "",
        "The frozen weights (`mi-weights.json`) are unchanged by this analysis.",
        "",
        "## 1. Optimism (same-size concordance inside each project, pooled)",
        "",
        f"- Index: in-sample {conc['insample']:.3f}, leave-one-project-out {conc['oof']:.3f} → optimism {conc['insample'] - conc['oof']:+.3f}.",
        f"- Current total (no fitting): {conc['score']:.3f}; equal-weight LLM mean {conc['llm']:.3f}.",
        f"- LOPO gain of index over total: {conc['oof'] - conc['score']:+.3f} (95% CI {glo:+.3f} to {ghi:+.3f}, files resampled within project, {BOOT_GAIN} resamples).",
        "",
        "## 2. Simpler indexes (no fitting, same pairs)",
        "",
        f"- Analysability only: {conc['a_only']:.3f}; analysability + comments, equal weights: {conc['a_c']:.3f}.",
        "",
        "## 3. Weight shares: full fit, each LOPO fold, bootstrap",
        "",
        "| criterion | full | " + " | ".join(f"without {p}" for p in fs.index) + f" | bootstrap median (2.5–97.5%) | bootstrap non-zero |",
        "|---|---|" + "---|" * len(fs.index) + "---|---|",
    ]
    for k in CRITERIA:
        lo, med, hi = np.percentile(bs[k], [2.5, 50, 97.5])
        md.append(f"| {k} | {full[k]:.0%} | " + " | ".join(f"{fs.loc[p, k]:.0%}" for p in fs.index) + f" | {med:.0%} ({lo:.0%}–{hi:.0%}) | {(bs[k] > 0).mean():.0%} |")
    md.append("")
    text = "\n".join(md)
    with open("results-mi-overfit.md", "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data-v3")
