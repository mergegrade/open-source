"""V3 recheck (2026-12-14, NOT in any preregistration): the 304 V3 Java files rescored with the current
engine (mergegrade-app main 81171d0, local wrangler dev, noCache), judged by V3-PREREGISTRATION's
original rule, and compared with the scores stored on 2026-12-09 (v3-scores.jsonl).

    uv run -q --python 3.12 --with pandas --with numpy --with scipy --with statsmodels python3 v3_recheck.py <data-v3>
    → results-v3-recheck.md (labels are read from <data-v3>/v3-labels.csv and never printed or written here)
"""
import json
import sys

import numpy as np
import pandas as pd

from v3_analyze import BOOT, SEED, boot_ci, concordance, ordinal_lr, verdict

CRITERIA = ["cohesion", "analysability", "naming", "error_handling", "types", "testability", "comments", "dead_code", "file_length", "unchecked_casts"]


def load(path):
    return {r["file"]: r for r in (json.loads(l) for l in open(path) if l.strip()) if r.get("status") == "scored"}


def main(data_dir):
    old, new = load("v3-scores.jsonl"), load("v3-recheck-scores.jsonl")
    files = pd.read_csv("v3-files.csv", dtype=str)
    labels = pd.read_csv(f"{data_dir}/v3-labels.csv", dtype={"file": str})
    files = files.merge(labels[["file", "expert"]], on="file", how="inner")
    rows = []
    for _, f in files.iterrows():
        if f["file"] in old and f["file"] in new:
            o, n = old[f["file"]], new[f["file"]]
            rows.append({"file": f["file"], "project": f["project"], "lines": n["lines"], "expert": f["expert"], "score": n["score"], "llm": n["llm"],
                         "old_score": o["score"], "old_llm": o["llm"], **{f"d_{c}": n["criteria"][c] - o["criteria"][c] for c in CRITERIA}})
    df = pd.DataFrame(rows).dropna(subset=["expert"]).reset_index(drop=True)
    res = {}
    for name, col in [("recheck", "score"), ("stored", "old_score")]:
        d = df.rename(columns={col: "_s"}).assign(score=lambda x: x["_s"])
        coef, p = ordinal_lr(d, "score")
        conc = concordance(d, "score")
        lo, hi = boot_ci(d, "score", np.random.default_rng(SEED))
        res[name] = {"coef": coef, "p": p, "conc": conc, "lo": lo, "hi": hi, "verdict": verdict(p, coef, conc)}
    lcoef, lp = ordinal_lr(df, "llm")
    res["recheck_llm"] = {"coef": lcoef, "p": lp, "conc": concordance(df, "llm")}
    delta = (df["score"] - df["old_score"]).round(1)
    q = np.percentile(delta, [0, 5, 25, 50, 75, 95, 100])
    crit = {c: (float(df[f"d_{c}"].mean()), float((df[f"d_{c}"].round(1) != 0).mean())) for c in CRITERIA}
    proj = df.assign(delta=delta).groupby("project")["delta"].agg(["count", "mean"])
    line_rho = float(pd.Series(delta).corr(np.log(df["lines"]), method="spearman"))

    f = lambda r: f"score coefficient {r['coef']:.3f} per point, LR p = {r['p']:.2g}; same-size concordance {r['conc']:.3f} (95% CI {r['lo']:.3f} to {r['hi']:.3f}) → **{r['verdict']}**"
    md = [
        "**Recheck not in any preregistration** (asked for on 2026-12-14 after DT's guard G2 found the current engine "
        "reproduced only 3 of 20 stored V3 scores). V3's original rule is applied unchanged.", "",
        "# V3 recheck: the Java expert test with the current engine", "",
        f"Engine: mergegrade-app main 81171d0 under local `wrangler dev`, noCache, as Java (`languageName`), one request at a time; "
        f"production not called. Files scored in both runs: {len(df)}. Scores: `v3-recheck-scores.jsonl`. Labels stay in `data-v3/` and are not printed.", "",
        "## Verdict by V3-PREREGISTRATION's rule (positive coefficient with LR p < .01, and concordance ≥ 0.65)", "",
        f"- **Current engine (2026-12-14):** {f(res['recheck'])}.",
        f"- Stored scores (2026-12-09, same files): {f(res['stored'])}.",
        f"- LLM criteria only, current engine: coefficient {lcoef:.3f}, LR p = {lp:.2g}; concordance {res['recheck_llm']['conc']:.3f}.", "",
        "## How the scores changed (current − stored, points)", "",
        f"- Mean {delta.mean():+.2f}, median {q[3]:+.1f}; 5th–95th percentile {q[1]:+.1f} to {q[5]:+.1f}; range {q[0]:+.1f} to {q[6]:+.1f}.",
        f"- Within 0.1: {(delta.abs() <= 0.1).mean():.1%}; within 2: {(delta.abs() <= 2).mean():.1%}; lower: {(delta < 0).mean():.1%}; higher: {(delta > 0).mean():.1%}.",
        f"- Spearman of the change with log(lines): {line_rho:+.2f}.", "",
        "| criterion | mean change (1–5) | share of files changed |", "|---|---|---|",
        *[f"| {c} | {m:+.3f} | {s:.1%} |" for c, (m, s) in crit.items()], "",
        "| project | files | mean change |", "|---|---|---|",
        *[f"| {k} | {int(r['count'])} | {r['mean']:+.2f} |" for k, r in proj.iterrows()], "",
    ]
    text = "\n".join(md)
    open("results-v3-recheck.md", "w").write(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
