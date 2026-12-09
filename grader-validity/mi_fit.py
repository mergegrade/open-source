"""Fit MI-1 on V3 (MI-PREREGISTRATION.md) and freeze the weights.

Inputs: v3-scores.jsonl (committed) and data-v3/v3-labels.csv (file, expert; not committed).
Outputs: mi-weights.json and results-mi.md. Prints no label values.
    python mi_fit.py [data-v3]
"""
import json
import sys

import numpy as np
import pandas as pd

from mi_index import CRITERIA, concordance_within, criteria_frame, fit_weights, index, lopo, size_quartile, weights_file


def load(data_dir):
    rows = [json.loads(l) for l in open("v3-scores.jsonl") if l.strip()]
    rows = [r for r in rows if r.get("status") == "scored"]
    df = pd.DataFrame({"file": [r["file"] for r in rows], "project": [r["project"] for r in rows], "lines": [r["lines"] for r in rows], "score": [r["score"] for r in rows], "llm": [r["llm"] for r in rows]})
    df = pd.concat([df, criteria_frame([r["criteria"] for r in rows])], axis=1)
    labels = pd.read_csv(f"{data_dir}/v3-labels.csv", dtype={"file": str})
    df = df.merge(labels[["file", "expert"]], on="file", how="inner")
    df["neg_lines"] = -df["lines"]
    return df.dropna(subset=["expert", *CRITERIA]).reset_index(drop=True)


def main(data_dir):
    df = load(data_dir)
    weights = fit_weights(df)
    df["index"] = index(df, weights)
    comps = ["score", "llm", "neg_lines"]
    pooled, per = lopo(df, comps)
    q = size_quartile(df)
    insample = {c: (lambda gt: gt[0] / gt[1])(concordance_within(df, c, q)) for c in ["index", *comps]}
    adopted = pooled["index"] >= pooled["score"]
    note = "LOPO concordance index >= total: confirmatory V4 test" if adopted else "LOPO concordance index < total: V4 test exploratory"
    with open("mi-weights.json", "w") as f:
        json.dump(weights_file(weights, len(df), note), f, indent=2)
        f.write("\n")
    norm = {k: w / sum(weights.values()) for k, w in weights.items()} if sum(weights.values()) else weights
    md = [
        "# MI-1: maintainability index fitted on V3 (Java, expert ratings)",
        "",
        f"Files: {len(df)} in {df['project'].nunique()} projects. Weights frozen in `mi-weights.json` before any V4 label or score exists.",
        "",
        "## Weights (ordinal logit beyond log(lines), negatives removed)",
        "",
        "| criterion | weight | share of index |",
        "|---|---|---|",
        *[f"| {k} | {weights[k]:.3f} | {norm[k]:.1%} |" for k in CRITERIA],
        "",
        "## Leave-one-project-out, same-size concordance (held-out project, lines quartiles within it)",
        "",
        f"- Pooled: index **{pooled['index']:.3f}**, current total {pooled['score']:.3f}, equal-weight LLM mean {pooled['llm']:.3f}, fewer lines {pooled['neg_lines']:.3f}.",
        f"- **Rule: {'index ≥ total → V4 test is confirmatory' if adopted else 'index < total → V4 test is exploratory only'}.**",
        "",
        "| held-out project | files | index | total | LLM mean | fewer lines |",
        "|---|---|---|---|---|---|",
        *[f"| {r.project} | {r.files} | {r['index']:.3f} | {r.score:.3f} | {r.llm:.3f} | {r.neg_lines:.3f} |" for _, r in per.iterrows()],
        "",
        f"In-sample (not a test; weights fit on these files): index {insample['index']:.3f}, total {insample['score']:.3f}, LLM mean {insample['llm']:.3f}.",
        "",
    ]
    text = "\n".join(md)
    with open("results-mi.md", "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data-v3")
