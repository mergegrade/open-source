#!/usr/bin/env python3
"""T1 analysis (T1-PREREGISTRATION.md).

    uv run --with statsmodels --with pandas --with scipy python3 t1_analyze.py ~/Programming/goodcodebench-data
    → results-t1.json and printed summary (results-t1.md is written by hand from the JSON)

Scores are entered with the sign flipped (neg_h8 = −h8, neg_h9 = −h9) so that, as for the V6 file
score, higher means better in every concordance and model below.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from e2_analyze import beyond_size, comparison_label, pooled_within_sd, reading
from v6_analyze import clogit, concordance, informative, load, scored, summarise
from v6b_analyze import judge_flags
from v6d_analyze import paired_difference, subsets

HERE = Path(__file__).resolve().parent
CHECKS = ["dup", "leftover", "unused", "scope", "cc"]


def frame(data: Path) -> pd.DataFrame:
    df = load(data)
    flags = judge_flags(data)
    for k in ("nonsub", "behav", "files"):
        df[k] = [flags[(m, t)][k] for m, t in zip(df["model"], df["task"])]
    s = scored(df)
    s["log_lines"] = np.log(s["after_lines"].clip(lower=1))
    s["log_changed"] = np.log1p(s["changed"])
    s["file"] = s["after"]
    checks = pd.read_csv(HERE / "t1-checks.csv", keep_default_na=False, na_values=[""])
    checks = checks.rename(columns={"model": "model", "task": "task", "files": "patch_files"})
    m = s.merge(checks.drop(columns=["category"]), on=["model", "task"], how="inner")
    m["neg_h8"] = -m["h8"]
    m["neg_h9"] = -m["h9"]
    for c in CHECKS:
        m[f"neg_{c}"] = -m[c]
    return m


def likelihood_ratio(inf: pd.DataFrame, base: str, added: str) -> dict:
    """Does `added` improve a size-adjusted conditional logit that already has `base`?"""
    d = inf.dropna(subset=[base, added]).copy()
    for c in (base, added):
        d[f"z_{c}"] = d[c] / pooled_within_sd(d, c)
    try:
        f0 = clogit(d, [f"z_{base}", "log_lines", "log_changed"])
        f1 = clogit(d, [f"z_{base}", f"z_{added}", "log_lines", "log_changed"])
    except Exception as err:
        return {"error": str(err)}
    lr = 2 * (f1.llf - f0.llf)
    b, e = f1.params[f"z_{added}"], f1.bse[f"z_{added}"]
    return {"lr": round(float(lr), 3), "p": float(stats.chi2.sf(lr, 1)), "or_per_sd_added": round(math.exp(b), 3),
            "ci": [round(math.exp(b - 1.96 * e), 3), round(math.exp(b + 1.96 * e), 3)], "runs": len(d)}


def primary(t: pd.DataFrame, score: str) -> dict:
    sub = t.dropna(subset=[score])
    inf = informative(sub)
    out = {
        "runs": len(sub), "informative_tasks": int(inf["task"].nunique()),
        "concordance": summarise(concordance(inf, score)),
        "concordance_v6_file_same_runs": summarise(concordance(inf, "file")),
        "minus_file": paired_difference(sub, score, "file"),
        "beyond_size": beyond_size(inf, score),
        "beyond_size_v6_file_same_runs": beyond_size(inf, "file"),
    }
    out["comparison"] = comparison_label(out["minus_file"].get("ci"))
    out["reading"] = reading(out["minus_file"], out["beyond_size"])
    return out


def main() -> None:
    data = Path(sys.argv[1]).expanduser()
    m = frame(data)
    out: dict = {"rows": len(m), "errors": int(m["error"].notna().sum()),
                 "errors_by_phase": m[m["error"].notna()].groupby("phase").size().to_dict()}
    ok = m[m["error"].isna()].copy()
    dev, t = ok[ok["phase"] == "dev"], ok[ok["phase"] == "test"]
    assert not (set(dev["task"]) & set(t["task"])), "a dev task appears in the test set"
    out["dev_note"] = "dev tasks were used only to find implementation errors; nothing below uses them"

    out["primary"] = {"h8": primary(t, "neg_h8"), "h9": primary(t, "neg_h9")}

    inf = informative(t)
    sec: dict = {}
    sec["flag_rates"] = {c: round(float((t[c] > 0).mean()), 3) for c in CHECKS}
    sec["h8_distribution"] = t["h8"].value_counts().sort_index().to_dict()
    sec["per_check"] = {c: summarise(concordance(inf, f"neg_{c}")) for c in CHECKS}
    sec["by_concern"] = {cat: {"runs": len(g), "h8": summarise(concordance(informative(g), "neg_h8")),
                               "v6_file": summarise(concordance(informative(g), "file")),
                               **{c: summarise(concordance(informative(g), f"neg_{c}")) for c in CHECKS}}
                         for cat, g in t.groupby("category")}
    sec["subsets"] = {name: {"h8": summarise(concordance(informative(sub), "neg_h8")),
                             "v6_file": summarise(concordance(informative(sub), "file")),
                             "h8_minus_file": paired_difference(sub, "neg_h8", "file")}
                      for name, sub in subsets(t).items()}
    sec["llm_added_to_h8"] = likelihood_ratio(inf, "neg_h8", "file")
    sec["h8_added_to_llm"] = likelihood_ratio(inf, "file", "neg_h8")
    sec["by_language"] = {lang: {"runs": len(g), "h8": summarise(concordance(informative(g), "neg_h8")),
                                 "v6_file": summarise(concordance(informative(g), "file"))}
                          for lang, g in t.groupby("language")}
    centred = t.groupby("task")[["h8", "log_lines", "log_changed"]].transform(lambda x: x - x.mean())
    sec["within_task_spearman_h8_vs_log_lines"] = round(float(stats.spearmanr(centred["h8"], centred["log_lines"]).statistic), 3)
    sec["within_task_spearman_h8_vs_log_changed"] = round(float(stats.spearmanr(centred["h8"], centred["log_changed"]).statistic), 3)
    out["secondary"] = sec

    (HERE / "results-t1.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps({k: out[k] for k in ("rows", "errors", "errors_by_phase", "primary")}, indent=1, default=str))


if __name__ == "__main__":
    main()
