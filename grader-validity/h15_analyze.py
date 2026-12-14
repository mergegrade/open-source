"""H15/H16 analysis (H15-PREREGISTRATION.md): does the product's fix prompt make an agent restructure
code more than a generic instruction (H16), and does an improvement instruction work best on
middle-score files (H15)?

Inputs: h15-runs.csv (one row per run) and, once Aside has read them, h15-audit.csv.
Outputs results-h15.md and results-h15.json.
    python h15_analyze.py
"""
import json
import os

import numpy as np
import pandas as pd

SEED = 20261215
BOOT = 2000
IMPROVED_BY = 1.7  # N1's threshold for a total-score change that is more than a neutral edit
BANDS = ["low", "middle", "high"]
AUDIT_MIN = 0.85


def prepare(runs):
    """Adds improved; a run without an after-score (timeout, error) is not improved."""
    df = runs.copy()
    for col in ("valid", "structural", "changed"):
        df[col] = df[col].fillna(0).astype(int)
    df["delta"] = df["score_after"] - df["score_before"]
    df["improved"] = ((df["valid"] == 1) & (df["delta"] >= IMPROVED_BY)).astype(int)
    return df


def paired(df, col):
    """One row per file with the outcome under each prompt; files missing a prompt are left out."""
    wide = df.pivot_table(index="file_id", columns="prompt", values=col, aggfunc="first")
    return wide.dropna(subset=["G", "P"])


def interval(values):
    lo, hi = np.percentile(values, [2.5, 97.5])
    return float(lo), float(hi)


def paired_difference(df, col, seed=SEED, boot=BOOT):
    """Share under P minus share under G, bootstrap over files."""
    wide = paired(df, col)
    d = (wide["P"] - wide["G"]).to_numpy(dtype=float)
    rng = np.random.default_rng(seed)
    means = d[rng.integers(0, len(d), size=(boot, len(d)))].mean(axis=1)
    lo, hi = interval(means)
    return {"files": int(len(d)), "p": float(wide["P"].mean()), "g": float(wide["G"].mean()), "diff": float(d.mean()), "lo": lo, "hi": hi}


def audit_agreement(audit):
    if audit is None or not len(audit):
        return None
    return float((audit["rule"].astype(int) == audit["aside"].astype(int)).mean())


def h16_verdict(structural, valid, agreement):
    if agreement is None:
        return "pending (structural rule not audited yet)"
    if agreement < AUDIT_MIN:
        return f"no verdict (structural rule agrees with the audit on {agreement:.0%}, below {AUDIT_MIN:.0%})"
    if structural["diff"] >= 0.10 and structural["lo"] > 0:
        return "pass" if valid["diff"] >= -0.05 else "structure at a cost"
    if structural["diff"] <= -0.10 and structural["hi"] < 0:
        return "opposite"
    if structural["lo"] >= -0.10 and structural["hi"] <= 0.10:
        return "no difference"
    return "inconclusive"


def band_shares(df, col):
    return {b: float(df.loc[df["band"] == b, col].mean()) for b in BANDS}


def band_differences(df, col="improved", seed=SEED, boot=BOOT):
    """Middle minus low and middle minus high for the share of runs with col, bootstrap over files
    within each band (a file brings both of its runs)."""
    per_file = df.groupby(["band", "file_id"])[col].agg(["sum", "count"]).reset_index()
    by_band = {b: per_file.loc[per_file["band"] == b, ["sum", "count"]].to_numpy(dtype=float) for b in BANDS}
    rng = np.random.default_rng(seed)

    def draw(arr):
        idx = rng.integers(0, len(arr), size=(boot, len(arr)))
        return arr[idx, 0].sum(axis=1) / arr[idx, 1].sum(axis=1)

    point = {b: a[:, 0].sum() / a[:, 1].sum() for b, a in by_band.items()}
    boots = {b: draw(a) for b, a in by_band.items()}
    out = {"shares": {b: float(v) for b, v in point.items()}, "files": {b: int(len(a)) for b, a in by_band.items()}}
    for other in ("low", "high"):
        lo, hi = interval(boots["middle"] - boots[other])
        out[f"middle_minus_{other}"] = {"diff": float(point["middle"] - point[other]), "lo": lo, "hi": hi}
    return out


def h15_verdict(bands):
    a, b = bands["middle_minus_low"], bands["middle_minus_high"]
    if a["diff"] >= 0.15 and b["diff"] >= 0.15:
        return "pass" if a["lo"] > 0 and b["lo"] > 0 else "direction only"
    return "not supported"


def start_score_slope(df):
    """Logistic slope of improved on the start score, per 10 points, clustered by file."""
    import statsmodels.api as sm

    x = sm.add_constant(df["score_before"] / 10)
    try:
        res = sm.Logit(df["improved"], x).fit(disp=False, cov_type="cluster", cov_kwds={"groups": pd.factorize(df["file_id"])[0]})
    except Exception:  # all runs improved or none did: no slope to estimate
        return {"per10": float("nan"), "lo": float("nan"), "hi": float("nan")}
    b, se = float(res.params["score_before"]), float(res.bse["score_before"])
    return {"per10": b, "lo": b - 1.96 * se, "hi": b + 1.96 * se}


def pct(x):
    return f"{100 * x:.1f}%"


def pts(d):
    return f"{100 * d['diff']:+.1f} points (95% CI {100 * d['lo']:+.1f} to {100 * d['hi']:+.1f})"


def table(df):
    rows = ["| band | prompt | runs | changed | valid | structural | improved | mean score change | median lines changed (target / outside) | median output tokens |", "|---|---|---|---|---|---|---|---|---|---|"]
    for band in BANDS:
        for prompt in ("G", "P"):
            s = df[(df["band"] == band) & (df["prompt"] == prompt)]
            if not len(s):
                continue
            rows.append(f"| {band} | {prompt} | {len(s)} | {pct(s['changed'].mean())} | {pct(s['valid'].mean())} | {pct(s['structural'].mean())} | {pct(s['improved'].mean())} | {s['delta'].mean():+.2f} | {s['lines_target'].median():.0f} / {s['lines_outside'].median():.0f} | {s['output_tokens'].median():.0f} |")
    return rows


def analyze(runs, audit=None):
    df = prepare(runs)
    agreement = audit_agreement(audit)
    structural, valid = paired_difference(df, "structural"), paired_difference(df, "valid")
    improved = paired_difference(df, "improved")
    bands = band_differences(df)
    ok = df[df["valid"] == 1]
    both_valid = ok[ok.groupby("file_id")["prompt"].transform("nunique") == 2]
    result = {
        "runs": int(len(df)), "status": df["status"].value_counts().to_dict(), "audit_agreement": agreement,
        "h16": {"structural": structural, "valid": valid, "verdict": h16_verdict(structural, valid, agreement)},
        "h15": {**bands, "verdict": h15_verdict(bands)},
        "secondary": {
            "improved_p_minus_g": improved,
            "slope": start_score_slope(df),
            "structural_where_both_valid": paired_difference(both_valid, "structural") if len(both_valid) else None,
            "h15_by_prompt": {p: band_differences(df[df["prompt"] == p]) for p in ("G", "P")},
            "valid_by_band": band_shares(df, "valid"),
            "structural_rules": {c: float(df[c].mean()) for c in ("s_extract_function", "s_extract_module", "s_flatten") if c in df},
        },
    }
    return df, result


def report(df, r):
    h16, h15, sec = r["h16"], r["h15"], r["secondary"]
    agreement = "not run yet" if r["audit_agreement"] is None else pct(r["audit_agreement"])
    both = sec["structural_where_both_valid"]
    return "\n".join([
        "# H15 and H16 results: where and how an improvement instruction works",
        "",
        f"Runs: {r['runs']} ({r['status']}). Files per band: {h15['files']}. Structural rule against the Aside audit: {agreement}.",
        "",
        "## H16: product fix prompt (P) against a generic instruction (G)",
        "",
        f"- Structural change: P {pct(h16['structural']['p'])}, G {pct(h16['structural']['g'])}, difference {pts(h16['structural'])}, {h16['structural']['files']} files.",
        f"- Valid (tests, types, same exports): P {pct(h16['valid']['p'])}, G {pct(h16['valid']['g'])}, difference {pts(h16['valid'])}.",
        f"- **Verdict: {h16['verdict']}** (pass: +10 points or more with the lower bound above 0, and validity no more than 5 points lower).",
        "",
        "## H15: is the middle band where it works?",
        "",
        "Bands are terciles of the candidates under 85 (cuts 67.4 and 76.4), because only 2 candidates scored under 50 (Amendment 2). This compares 47–67, 68–76 and 77–84; the under-50 part of H15 is not tested.",
        "",
        f"- Improved (valid and score +{IMPROVED_BY} or more), both prompts: low {pct(h15['shares']['low'])}, middle {pct(h15['shares']['middle'])}, high {pct(h15['shares']['high'])}.",
        f"- Middle minus low {pts(h15['middle_minus_low'])}; middle minus high {pts(h15['middle_minus_high'])}.",
        f"- **Tercile comparison: {h15['verdict']}** (pass: both differences +15 points or more with lower bounds above 0). H15 as stated: not testable with these files.",
        f"- Improved against the start score, logistic slope per 10 points: {sec['slope']['per10']:+.2f} (95% CI {sec['slope']['lo']:+.2f} to {sec['slope']['hi']:+.2f}).",
        "",
        "## Secondary (no verdict)",
        "",
        f"- Improved share, P minus G: {pts(sec['improved_p_minus_g'])}.",
        "- Structural change where both runs of a file are valid: " + (f"{pts(both)}, {both['files']} files." if both else "no such files."),
        "- Valid share by band: " + ", ".join(f"{b} {pct(v)}" for b, v in sec["valid_by_band"].items()) + ".",
        "- Structural rules fired (share of runs): " + ", ".join(f"{k[2:]} {pct(v)}" for k, v in sec["structural_rules"].items()) + ".",
        *["- Improved by band, prompt " + p + ": " + ", ".join(f"{b} {pct(v)}" for b, v in d["shares"].items()) for p, d in sec["h15_by_prompt"].items()],
        "",
        *table(df),
        "",
    ])


def main():
    runs = pd.read_csv("h15-runs.csv")
    audit = pd.read_csv("h15-audit.csv") if os.path.exists("h15-audit.csv") else None
    df, result = analyze(runs, audit)
    text = report(df, result)
    with open("results-h15.md", "w") as f:
        f.write(text)
    with open("results-h15.json", "w") as f:
        json.dump(result, f, indent=1)
    print(text)


if __name__ == "__main__":
    main()
