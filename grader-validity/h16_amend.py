"""H16 Amendment 1 (H16-AMENDMENT-1.md): H16 recomputed with Aside's structural labels on all 120 runs.

Uses h15_analyze.py's prepare, paired_difference and h16_verdict unchanged. Inputs: h15-runs.csv,
h16-aside.csv, h15-audit.csv. Outputs results-h16-amendment.md and .json.
    python h16_amend.py
"""
import json

import pandas as pd

from h15_analyze import h16_verdict, paired_difference, prepare


def pct(x):
    return f"{100 * x:.1f}%"


def pts(d):
    return f"{100 * d['diff']:+.1f} points (95% CI {100 * d['lo']:+.1f} to {100 * d['hi']:+.1f})"


def main():
    runs = pd.read_csv("h15-runs.csv")
    aside = pd.read_csv("h16-aside.csv")
    audit = pd.read_csv("h15-audit.csv")
    df = prepare(runs)
    merged = df.merge(aside, on=["file_id", "prompt"], how="left", validate="one_to_one")
    if merged["aside"].isna().any():
        raise SystemExit("a run has no Aside label")
    rule_agreement = float((merged["structural"] == merged["aside"]).mean())
    df_a = merged.assign(structural=merged["aside"].astype(int))
    structural = paired_difference(df_a, "structural")
    valid = paired_difference(df_a, "valid")
    # The audited labeller is the measure here, so the audit gate is passed as met (1.0).
    verdict = h16_verdict(structural, valid, 1.0)
    again = audit.merge(aside, on=["file_id", "prompt"], suffixes=("_audit", "_new"))
    repeat_agreement = float((again["aside_audit"] == again["aside_new"]).mean())
    both_valid_files = df_a.pivot_table(index="file_id", columns="prompt", values="valid", aggfunc="first")
    keep = both_valid_files[(both_valid_files["G"] == 1) & (both_valid_files["P"] == 1)].index
    among_valid = paired_difference(df_a[df_a["file_id"].isin(keep)], "structural")
    result = {"runs": int(len(df_a)), "structural_aside": structural, "valid": valid, "verdict": verdict,
              "rule_vs_aside_agreement": rule_agreement, "audit_repeat_agreement": repeat_agreement,
              "audit_repeat_items": int(len(again)), "structural_where_both_valid": among_valid,
              "aside_structural_share": float(df_a["structural"].mean())}
    with open("results-h16-amendment.json", "w") as f:
        json.dump(result, f, indent=1)
    lines = [
        "# H16 Amendment 1 results: structural change judged by Aside (post hoc)",
        "",
        "Amendment: `H16-AMENDMENT-1.md`. Original H16 verdict, which stands: no verdict (rule agreed with the audit on 65%).",
        "",
        f"- Runs labelled: {result['runs']}; Aside calls structural {pct(result['aside_structural_share'])} of them.",
        f"- Structural change (Aside): P {pct(structural['p'])}, G {pct(structural['g'])}, difference {pts(structural)}, {structural['files']} files.",
        f"- Valid (unchanged): P {pct(valid['p'])}, G {pct(valid['g'])}, difference {pts(valid)}.",
        f"- **Amended verdict: {verdict}** (pass: +10 points or more with the lower bound above 0, and validity no more than 5 points lower).",
        "",
        "## Checks (no bar)",
        "",
        f"- Aside now against Aside in the audit, same {result['audit_repeat_items']} runs asked again in a new order: {pct(repeat_agreement)}.",
        f"- Structural rule against Aside, all 120 runs: {pct(rule_agreement)}.",
        f"- Structural change where both runs of a file are valid (Aside): {pts(among_valid)}, {among_valid['files']} files.",
        "",
        "Limit: Aside is one AI labeller; its labels are not ground truth.",
    ]
    with open("results-h16-amendment.md", "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
