"""H19 analysis (H19-PREREGISTRATION.md): does a file's change history predict reviewer flags beyond
the score, within a PR?

Inputs: V4's files, comments, final labels and scores; h19-history.csv and h19-prs.csv from
h19_collect.py. Outputs results-h19.md and results-h19.json.
    python h19_analyze.py
"""
import json

import numpy as np
import pandas as pd
from scipy import stats

from v4_analyze import clogit, file_table, jsonl, or_ci, within_pr_concordance

MIN_PRS = 100
SEED = 20261214
BOOT = 2000
BASE = ["score10", "log_lines", "log_changed", "new"]


def informative(df):
    g = df.groupby("pr_key")["group"]
    return df[g.transform("min").eq(0) & g.transform("max").eq(1)].reset_index(drop=True)


def usable(df, cols):
    """Drops columns with no within-PR variation left (a constant makes the fit singular)."""
    return [c for c in cols if (df.groupby("pr_key")[c].transform("nunique") > 1).any()]


def lr_test(df, reduced, added):
    """Likelihood-ratio test of reduced + added against reduced (1 df); also the added coefficient."""
    reduced = usable(df, reduced)
    full = clogit(df, reduced + [added])
    stat = 2 * (full.llf - clogit(df, reduced).llf)
    return {"coef": float(full.params[added]), "se": float(full.bse[added]), "lr": float(stat), "p": float(stats.chi2.sf(stat, 1))}


def lopo_predictor(df, cols):
    """Leave-one-PR-out linear predictor: each PR's files scored by a model fitted on the others."""
    out = pd.Series(np.nan, index=df.index)
    for pr in df["pr_key"].unique():
        held = df["pr_key"] == pr
        train = df[~held]
        fit_cols = usable(train, cols)
        res = clogit(train, fit_cols)
        out[held] = df.loc[held, fit_cols].to_numpy() @ res.params[fit_cols].to_numpy()
    return out


def pair_counts(df, col):
    """Per PR: (pairs where the flagged file has the higher value of col, ties 1/2; all pairs)."""
    rows = {}
    for pr, g in df.groupby("pr_key"):
        f, c = g.loc[g["group"] == 1, col].to_numpy(), g.loc[g["group"] == 0, col].to_numpy()
        d = f[:, None] - c[None, :]
        rows[pr] = ((d > 0).sum() + 0.5 * (d == 0).sum(), d.size)
    return pd.DataFrame.from_dict(rows, orient="index", columns=["good", "total"])


def concordance_diff(counts_a, counts_b, seed=SEED, boot=BOOT):
    """Pooled concordance of a minus b with a paired bootstrap over PRs (percentile 95% CI)."""
    a, b = counts_a.to_numpy(), counts_b.loc[counts_a.index].to_numpy()
    point = a[:, 0].sum() / a[:, 1].sum() - b[:, 0].sum() / b[:, 1].sum()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), size=(boot, len(a)))
    diffs = a[idx, 0].sum(1) / a[idx, 1].sum(1) - b[idx, 0].sum(1) / b[idx, 1].sum(1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"diff": float(point), "lo": float(lo), "hi": float(hi), "a": float(a[:, 0].sum() / a[:, 1].sum()), "b": float(b[:, 0].sum() / b[:, 1].sum())}


def verdict(n_prs, lr, diff):
    if n_prs < MIN_PRS:
        return f"no verdict (only {n_prs} informative PRs, below {MIN_PRS})"
    if lr["p"] < 0.01 and lr["coef"] < 0:
        return "opposite"
    if lr["p"] < 0.01 and diff["lo"] > 0:
        return "pass"
    if lr["p"] < 0.01:
        return "association only"
    return "not supported"


def evaluate(df, term, base=BASE):
    """LR test and leave-one-PR-out concordance gain of one history term over the base model."""
    df = informative(df)
    lr = lr_test(df, base, term)
    full = df.assign(lp=lopo_predictor(df, base + [term]))
    reduced = df.assign(lp=lopo_predictor(df, base))
    diff = concordance_diff(pair_counts(full, "lp"), pair_counts(reduced, "lp"))
    return {"prs": int(df["pr_key"].nunique()), "files": int(len(df)), "lr": lr, "diff": diff, "verdict": verdict(df["pr_key"].nunique(), lr, diff)}


def load():
    comments = pd.DataFrame(jsonl("v4-comments.jsonl"))
    df = file_table(pd.read_csv("v4-files.csv"), comments, pd.DataFrame(jsonl("v4-labels-final.jsonl")).drop_duplicates("id"), pd.DataFrame(jsonl("v4-scores.jsonl")))
    prs = pd.read_csv("h19-prs.csv")
    df = df.merge(pd.read_csv("h19-history.csv"), on="key", how="inner").merge(prs[["pr_key", "kind", "gap_days"]], on="pr_key")
    df["score10"], df["log_lines"], df["log_changed"] = df["score"] / 10, np.log(df["lines"]), np.log1p(df["changed"])
    for w in (90, 180, 365):
        for name in ("commits", "authors", "churn"):
            df[f"log_{name}_{w}"] = np.log1p(df[f"{name}_{w}"])
    med = df.groupby("repo")[["commits_180", "score"]].transform("median")
    df["hotspot"] = ((df["commits_180"] > med["commits_180"]) & (df["score"] < med["score"])).astype(int)
    return informative(df), prs


def row(name, r):
    lr, d = r["lr"], r["diff"]
    return f"| {name} | {r['prs']} / {r['files']} | {lr['coef']:+.3f} ({lr['se']:.3f}) | {lr['p']:.2g} | {d['a']:.3f} vs {d['b']:.3f} | {d['diff']:+.3f} ({d['lo']:+.3f} to {d['hi']:+.3f}) | {r['verdict']} |"


def main():
    df, prs = load()
    primary = evaluate(df, "log_commits_180")
    table = {
        "authors, 180 days": evaluate(df, "log_authors_180"),
        "churn, 180 days": evaluate(df, "log_churn_180"),
        "commits, 90 days": evaluate(df, "log_commits_90"),
        "commits, 365 days": evaluate(df, "log_commits_365"),
        "hotspot flag": evaluate(df, "hotspot"),
        "no size terms": evaluate(df, "log_commits_180", ["score10", "new"]),
        "JS/TS only": evaluate(df[df["python"] == 0], "log_commits_180"),
        "Python only": evaluate(df[df["python"] == 1], "log_commits_180"),
        "without files the PR adds": evaluate(df[df["new"] == 0], "log_commits_180", ["score10", "log_lines", "log_changed"]),
        "without modified files missing at the base": evaluate(df[(df["new"] == 1) | (df["exists_at_base"] == 1)], "log_commits_180"),
        "without PRs whose base is over 60 days old": evaluate(df[df["gap_days"] <= 60], "log_commits_180"),
    }
    full_lp = df.assign(lp=lopo_predictor(df, BASE + ["log_commits_180"]))
    raw = df.assign(neg=-df["score"], hist=df["log_commits_180"])
    vs_score = concordance_diff(pair_counts(full_lp, "lp"), pair_counts(raw, "neg"))
    hist_alone = pair_counts(raw, "hist")
    reduced_or = or_ci(clogit(df, usable(df, BASE)), "score10")
    full_or = or_ci(clogit(df, usable(df, BASE) + ["log_commits_180"]), "score10")
    rho = {c: float(stats.spearmanr(df["commits_180"], df[c]).statistic) for c in ("score", "lines", "changed")}
    kinds = prs["kind"].value_counts().to_dict()
    lr, d = primary["lr"], primary["diff"]
    md = [
        "# H19 results: change history and reviewer flags",
        "",
        f"PRs by merge kind: {kinds}. Informative PRs analysed: {primary['prs']}; files: {primary['files']} (flagged {int((df['group'] == 1).sum())}, clean {int((df['group'] == 0).sum())}).",
        f"Commits in the 180 days before the base: median {df['commits_180'].median():.0f}, mean {df['commits_180'].mean():.1f}, zero for {int((df['commits_180'] == 0).sum())} files ({int(df['new'].sum())} added by the PR).",
        "",
        "## Primary",
        "",
        f"1. History term log(1 + commits in 180 days) added to score/10 + log(lines) + log(1 + changed) + new: coefficient {lr['coef']:+.3f} (SE {lr['se']:.3f}), LR {lr['lr']:.2f}, p = {lr['p']:.2g}.",
        f"2. Leave-one-PR-out within-PR concordance: with history {d['a']:.3f}, without {d['b']:.3f}, difference {d['diff']:+.3f} (95% CI {d['lo']:+.3f} to {d['hi']:+.3f}).",
        "",
        f"**Verdict: {primary['verdict']}** (pass: LR p < .01 with a positive coefficient, and the concordance difference's lower bound > 0).",
        "",
        "## Secondary (no verdict)",
        "",
        f"- Full model against the raw score: {vs_score['a']:.3f} vs {vs_score['b']:.3f}, difference {vs_score['diff']:+.3f} ({vs_score['lo']:+.3f} to {vs_score['hi']:+.3f}).",
        f"- History alone (flagged file has more commits than a clean file of the same PR): {hist_alone['good'].sum() / hist_alone['total'].sum():.3f}.",
        f"- Score's OR per 10 points: without history {reduced_or[0]:.3f} ({reduced_or[1]:.3f}–{reduced_or[2]:.3f}), with history {full_or[0]:.3f} ({full_or[1]:.3f}–{full_or[2]:.3f}).",
        f"- Spearman of commits in 180 days with score {rho['score']:+.2f}, lines {rho['lines']:+.2f}, changed lines {rho['changed']:+.2f}.",
        "",
        "| variant | PRs / files | coefficient (SE) | LR p | concordance with vs without | difference (95% CI) | would read as |",
        "|---|---|---|---|---|---|---|",
        *[row(name, r) for name, r in table.items()],
        "",
    ]
    text = "\n".join(md)
    with open("results-h19.md", "w") as f:
        f.write(text)
    with open("results-h19.json", "w") as f:
        json.dump({"primary": primary, "secondary": table, "vs_score": vs_score, "kinds": kinds, "spearman": rho}, f, indent=1)
    print(text)


if __name__ == "__main__":
    main()
