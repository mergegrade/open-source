"""H20 V4 part (h20-PREREGISTRATION.md): does cognitive complexity predict reviewer flags beyond
the score and size?

    python h20_analyze.py targets            # writes h20-targets.csv (V4 analysis set, PR ref)
    python h20_analyze.py analyze [measures] # reads h2x-measures.jsonl, writes h20-v4-cc.csv, results-h20-v4.md
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

import v4_analyze as v4

LABELS = "v4-labels-final.jsonl"
ALPHA = 0.01
TERMS = ["cc_max", "cc_excess", "cc_total"]
BASE = ["score10", "log_lines", "log_changed"]


def v4_table():
    files = pd.read_csv("v4-files.csv")
    comments = pd.DataFrame(v4.jsonl("v4-comments.jsonl"))
    labels = pd.DataFrame(v4.jsonl(LABELS)).drop_duplicates("id")
    scores = pd.DataFrame(v4.jsonl("v4-scores.jsonl"))
    df = v4.file_table(files, comments, labels, scores)
    refs = pd.read_csv("v4-prs.csv")
    refs["pr_key"] = refs["repo"] + "#" + refs["pr"].astype(str)
    return df.merge(refs[["pr_key", "ref"]], on="pr_key", how="left")


def targets():
    df = v4_table()
    out = df[["key", "repo", "pr", "path", "ref"]].rename(columns={"ref": "sha"})
    out.to_csv("h20-targets.csv", index=False)
    print(f"{len(out)} files, {df['pr_key'].nunique()} PRs -> h20-targets.csv")


def file_values(cc):
    """cc_max, cc_excess (sum over 15) and cc_total from a list of per-function values."""
    cc = [int(v) for v in cc]
    return {"cc_max": max(cc, default=0), "cc_excess": sum(max(0, v - 15) for v in cc), "cc_total": sum(cc), "functions": len(cc)}


def informative(df):
    g = df.groupby("pr_key")["group"]
    return df[g.transform("min").eq(0) & g.transform("max").eq(1)].reset_index(drop=True)


def lr_test(df, term):
    """Conditional logit LR test of log(1 + term) added to the V4 primary model."""
    d = df.copy()
    d["x"] = np.log1p(d[term])
    base = v4.clogit(d, BASE)
    full = v4.clogit(d, BASE + ["x"])
    lr = 2 * (full.llf - base.llf)
    b, se = full.params["x"], full.bse["x"]
    return {"coef": b, "or": np.exp(b), "lo": np.exp(b - 1.96 * se), "hi": np.exp(b + 1.96 * se), "p": stats.chi2.sf(lr, 1),
            "score_or10": np.exp(full.params["score10"]), "score_p": full.pvalues["score10"]}


def verdict_v4(r, n_prs):
    if n_prs < v4.MIN_PRS:
        return f"no verdict (only {n_prs} informative PRs, below {v4.MIN_PRS})"
    return "criterion met" if (r["p"] < ALPHA and r["coef"] > 0) else "criterion not met"


def concordance_more_complex(df, col):
    """Share of (flagged, clean) same-PR pairs where the flagged file has the higher value (ties ½)."""
    d = df.copy()
    d["neg"] = -d[col]
    return v4.within_pr_concordance(d, "neg")


def load_measures(path):
    m = pd.DataFrame(v4.jsonl(path))
    m["key"] = m["repo"] + "@" + m["sha"] + ":" + m["path"]
    return m.drop_duplicates("key").set_index("key")


def build(measures_path):
    df = v4_table()
    m = load_measures(measures_path)
    df["mkey"] = df["repo"] + "@" + df["ref"] + ":" + df["path"]
    df["status"] = df["mkey"].map(m["status"]).fillna("not_measured")
    counts = df["status"].value_counts().to_dict()
    ok = df[df["status"] == "ok"].copy()
    vals = pd.DataFrame([file_values(c) for c in ok["mkey"].map(m["cc"])], index=ok.index)
    ok = pd.concat([ok, vals], axis=1)
    ok["score10"] = ok["score"] / 10
    ok["log_lines"] = np.log(ok["lines"])
    ok["log_changed"] = np.log1p(ok["changed"])
    return informative(ok), counts, len(df), df["pr_key"].nunique()


def fmt(r):
    return f"OR per log-unit {r['or']:.3f} (95% CI {r['lo']:.3f}–{r['hi']:.3f}), LR p = {r['p']:.2g}; score OR/10 pts with it {r['score_or10']:.3f} (p {r['score_p']:.2g})"


def lang_rows(df):
    rows = []
    for name, sub in [("JS/TS", df[df["python"] == 0]), ("Python", df[df["python"] == 1])]:
        sub = informative(sub)
        n = sub["pr_key"].nunique()
        rows.append(f"| {name} | {n} | {fmt(lr_test(sub, 'cc_max')) if n >= 20 else 'too few'} |")
    return rows


def analyze(measures_path):
    df, counts, n_before, prs_before = build(measures_path)
    n_prs = df["pr_key"].nunique()
    main = lr_test(df, "cc_max")
    sec = {t: lr_test(df, t) for t in TERMS[1:]}
    out = df[["key", "group", "score", "lines", "cc_max", "cc_excess", "cc_total", "functions"]]
    out.to_csv("h20-v4-cc.csv", index=False)
    md = [
        "# H20 results, V4 part: cognitive complexity and reviewer flags",
        "",
        f"V4 analysis set: {n_before} files in {prs_before} PRs. Measure status: {counts}. "
        f"Informative after drops: {n_prs} PRs, {len(df)} files (flagged {int((df['group'] == 1).sum())}, clean {int((df['group'] == 0).sum())}).",
        "",
        "## Primary",
        "",
        f"- flagged ~ score/10 + log(lines) + log(1 + changed) + log(1 + cc_max), conditional logit by PR: {fmt(main)}.",
        f"- **V4 criterion: {verdict_v4(main, n_prs)}** (p < .01 and positive). H20 passes only if the V3 criterion (Mac) also holds.",
        "",
        "## Secondary (no verdict)",
        "",
        *[f"- log(1 + {t}) instead: {fmt(r)}." for t, r in sec.items()],
        f"- Within-PR concordance, flagged file more complex (cc_max): {concordance_more_complex(df, 'cc_max'):.3f}; score: {v4.within_pr_concordance(df, 'score'):.3f}.",
        f"- Spearman cc_max with score {stats.spearmanr(df['cc_max'], df['score']).statistic:.3f}, with log(lines) {stats.spearmanr(df['cc_max'], df['lines']).statistic:.3f}.",
        f"- cc_max median flagged {df.loc[df['group'] == 1, 'cc_max'].median():.0f}, clean {df.loc[df['group'] == 0, 'cc_max'].median():.0f}; files with cc_max > 15: flagged {(df.loc[df['group'] == 1, 'cc_max'] > 15).mean():.1%}, clean {(df.loc[df['group'] == 0, 'cc_max'] > 15).mean():.1%}.",
        "",
        "| language | informative PRs | log(1 + cc_max) added |",
        "|---|---|---|",
        *lang_rows(df),
        "",
    ]
    text = "\n".join(md)
    with open("results-h20-v4.md", "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    if sys.argv[1] == "targets":
        targets()
    else:
        analyze(sys.argv[2] if len(sys.argv) > 2 else "h2x-measures.jsonl")
