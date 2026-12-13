#!/usr/bin/env python3
"""SIZE (SIZE-PREREGISTRATION.md): take file length out of the score and test it on V6, V4, V3 and E1.

The length slope comes from reference files whose labels are never read. No new scoring.

    python size_adjust.py <goodcodebench-data> <v3-labels.csv>   → results-size.json (aggregates only)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from v4_analyze import file_table
from v6_analyze import concordance, informative, load, scored
from v6b_analyze import size_matched
from v6e_prepare import CODE_EXT, ext

HERE = Path(__file__).resolve().parent
SEED, RESAMPLES = 20261215, 2000
LO, HI, CENTRE, NEIGHBOURS = 10, 2000, 200, 100
FORMS = ["linear", "percentile"]


def jsonl(name):
    return [json.loads(line) for line in open(HERE / name) if line.strip()]


def log_len(lines):
    return np.log(np.clip(np.asarray(lines, dtype=float), LO, HI))


def language(path):
    """(route, language) of a path: the product scores TS/JS and Python, the research path the rest."""
    e = ext(path)
    if e == "py":
        return "product", "Python"
    name = CODE_EXT[e]
    return ("product", "TS/JS") if name is None else ("research", name)


def slope(ref):
    """Least-squares slope of score on ln(lines) with one intercept per language."""
    x = pd.Series(log_len(ref["lines"]), index=ref.index)
    y = ref["score"].astype(float)
    xc, yc = x - x.groupby(ref["language"]).transform("mean"), y - y.groupby(ref["language"]).transform("mean")
    return float((xc * yc).sum() / (xc**2).sum())


class Adjuster:
    def __init__(self, ref):
        self.b = slope(ref)
        order = np.argsort(log_len(ref["lines"]), kind="stable")
        self.x, self.y = log_len(ref["lines"])[order], ref["score"].to_numpy(float)[order]

    def linear(self, score, lines):
        return np.asarray(score, dtype=float) - self.b * (log_len(lines) - math.log(CENTRE))

    def percentile(self, score, lines):
        out = []
        for s, x in zip(np.asarray(score, dtype=float), log_len(lines)):
            near = self.y[np.argsort(np.abs(self.x - x), kind="stable")[:NEIGHBOURS]]
            out.append(100 * ((near < s).sum() + 0.5 * (near == s).sum()) / len(near))
        return np.array(out)


def adjust(df, adjusters):
    """Add one column per form, using each row's route."""
    df = df.copy()
    for form in FORMS:
        df[form] = np.nan
        for route, adj in adjusters.items():
            m = (df["route"] == route).to_numpy()
            if m.any():
                df.loc[m, form] = getattr(adj, form)(df.loc[m, "score"], df.loc[m, "lines"])
    return df


def interval(values, level=95):
    a = (100 - level) / 2
    return [round(float(v), 4) for v in np.percentile(values, [a, 100 - a])]


def paired(a, b):
    """Difference of two {group: (wins, pairs)} tables on the same pairs, bootstrap over groups."""
    keys = sorted(a)
    assert keys == sorted(b)
    wa, wb, n = (np.array(v, dtype=float) for v in ([a[k][0] for k in keys], [b[k][0] for k in keys], [a[k][1] for k in keys]))
    idx = np.random.default_rng(SEED).integers(0, len(keys), (RESAMPLES, len(keys)))
    diffs = (wa[idx].sum(1) - wb[idx].sum(1)) / n[idx].sum(1)
    return {"adjusted": round(wa.sum() / n.sum(), 4), "raw": round(wb.sum() / n.sum(), 4),
            "difference": round((wa.sum() - wb.sum()) / n.sum(), 4), "ci": interval(diffs), "groups": len(keys), "pairs": int(n.sum())}


def pr_table(df, col):
    out = {}
    for k, g in df.groupby("pr_key"):
        d = g.loc[g["group"] == 1, col].to_numpy()[:, None] - g.loc[g["group"] == 0, col].to_numpy()[None, :]
        out[k] = ((d < 0).sum() + 0.5 * (d == 0).sum(), d.size)
    return out


def expert_difference(df, col):
    """All-pairs concordance with the expert rating, adjusted minus raw, bootstrap over files."""
    e = df["expert"].to_numpy(float)
    de = np.sign(e[:, None] - e[None, :])

    def wins(c):
        s = df[c].to_numpy(float)
        ds = np.sign(s[:, None] - s[None, :])
        return np.where(de == 0, 0, np.where(ds == 0, 0.5, ds == de)).astype(float)

    wa, wb, n = wins(col), wins("score"), (de != 0).astype(float)
    rng = np.random.default_rng(SEED)
    diffs = []
    for _ in range(RESAMPLES):
        w = np.bincount(rng.integers(0, len(e), len(e)), minlength=len(e)).astype(float)
        diffs.append((w @ (wa - wb) @ w) / (w @ n @ w))
    return {"adjusted": round(wa.sum() / n.sum(), 4), "raw": round(wb.sum() / n.sum(), 4),
            "difference": round((wa - wb).sum() / n.sum(), 4), "ci": interval(diffs), "files": len(e)}


def mean_ci(values):
    v = np.asarray(values, dtype=float)
    boots = v[np.random.default_rng(SEED).integers(0, len(v), (RESAMPLES, len(v)))].mean(1)
    return {"mean": round(float(v.mean()), 3), "ci95": interval(boots), "ci90": interval(boots, 90), "n": len(v)}


def split_gains(e1, col):
    """Per file id: the line-weighted score after the split minus the original's."""
    t = {(r.id, r.version): r for r in e1.itertuples()}
    out = {}
    for i in sorted({k[0] for k in t}):
        o, m, p = (t.get((i, v)) for v in ("original", "S1_main", "S1_part"))
        if o and m and p:
            out[i] = (getattr(m, col) * m.lines + getattr(p, col) * p.lines) / (m.lines + p.lines) - getattr(o, col)
    return out


def within_rho(df, col):
    s = pd.DataFrame({"task": df["task"], "v": df[col], "x": log_len(df["lines"])})
    c = s.groupby("task")[["v", "x"]].transform(lambda g: g - g.mean())
    return round(float(stats.spearmanr(c["v"], c["x"]).statistic), 3)


def judge(ci):
    if ci[0] > 0:
        return "better"
    if ci[1] < 0:
        return "worse"
    return "not worse" if ci[0] > -0.03 else "unclear"


def reading(g, r, x, s, rho):
    removes = abs(rho) < 0.10 and s["ci90"][0] > -1 and s["ci90"][1] < 1
    out = {"removes_length": bool(removes), "G": judge(g["ci"]), "R": judge(r["ci"]), "X": judge(x["ci"])}
    marks = [out[k] for k in "GRX"]
    if "worse" in marks:
        out["decision"] = "leave the score as it is: length carries information"
    elif removes and all(m in ("better", "not worse") for m in marks):
        out["decision"] = "propose for the product"
    else:
        out["decision"] = "inconclusive: leave the score as it is"
    return out


def with_route(df):
    pairs = [language(p) for p in df["path"]]
    return df.assign(route=[p[0] for p in pairs], language=[p[1] for p in pairs])


def main(data, labels_path):
    # V4: test files, and the reference files from every other pull request.
    v4 = pd.DataFrame(jsonl("v4-scores.jsonl"))
    v4_labels = pd.DataFrame(jsonl("v4-labels-final.jsonl")).drop_duplicates("id")
    r_df = with_route(file_table(pd.read_csv(HERE / "v4-files.csv"), pd.DataFrame(jsonl("v4-comments.jsonl")), v4_labels, v4))
    ref = v4[(v4["status"] == "scored") & v4["score"].notna()].drop_duplicates("key").copy()
    ref["pr_key"], ref["path"] = ref["key"].str.split(":", n=1).str[0], ref["key"].str.split(":", n=1).str[1]
    e1_files = pd.read_csv(HERE / "e1-files.csv")
    e1_keys = set(e1_files["repo"] + "#" + e1_files["pr"].astype(str) + ":" + e1_files["path"])
    product = with_route(ref[~ref["pr_key"].isin(set(r_df["pr_key"])) & ~ref["key"].isin(e1_keys)])

    # GoodCodeBench: before files as the reference, reviewed after files as the test.
    v6 = {r["key"]: r for r in jsonl("v6-scores.jsonl")}
    before = []
    for r in jsonl("v6e-scores.jsonl"):
        src = v6.get(r["reused"]) if "reused" in r else r
        if r["kind"] == "before" and src and src["status"] == "scored":
            before.append({"path": r["key"].split(":", 1)[1].rsplit(":", 1)[0], "score": src["score"], "lines": src["lines"]})
    research = with_route(pd.DataFrame(before))
    research = research[research["route"] == "research"]
    adjusters = {"product": Adjuster(product), "research": Adjuster(research)}

    g = scored(load(Path(data).expanduser()))
    paths = pd.read_csv(HERE / "v6-runs.csv").set_index(["model_id", "task_id"])["reviewed_file"]
    g["path"] = [paths[(m, t)] for m, t in zip(g["model"], g["task"])]
    g["lines"] = [v6[f"after:{m}:{t}"]["lines"] for m, t in zip(g["model"], g["task"])]
    g["score"] = g["after"].astype(float)
    g = adjust(with_route(g), adjusters)
    r_df = adjust(r_df, adjusters)

    v3 = pd.DataFrame(jsonl("v3-scores.jsonl"))
    v3 = v3[v3["status"] == "scored"].merge(pd.read_csv(Path(labels_path).expanduser(), dtype={"file": str})[["file", "expert"]], on="file")
    x_df = adjust(v3.dropna(subset=["expert"]).assign(route="research"), adjusters)

    e1 = pd.DataFrame(jsonl("e1-scores.jsonl"))
    route_of = {i: language(p)[0] for i, p in zip(e1_files["id"].astype(str), e1_files["path"])}
    e1 = e1[(e1["status"] == "scored") & e1["score"].notna()].assign(id=lambda d: d["id"].astype(str))
    e1 = adjust(e1.assign(route=e1["id"].map(route_of)), adjusters)
    t2 = pd.DataFrame(jsonl("t2-scores.jsonl"))
    t2 = t2[(t2["version"] == "clean") & (t2["status"] == "scored")].assign(id=lambda d: d["id"].astype(str))
    t2 = adjust(t2.assign(route=t2["id"].map(route_of)), adjusters)

    inf = informative(g)
    raw_split = mean_ci(list(split_gains(e1, "score").values()))
    g_raw, r_raw = concordance(inf, "score"), pr_table(r_df, "score")
    checks = {"V6": paired(g_raw, g_raw)["raw"], "V4": paired(r_raw, r_raw)["raw"], "E1": raw_split["mean"]}
    if abs(checks["V6"] - 0.612) > 0.005 or abs(checks["V4"] - 0.598) > 0.005 or abs(checks["E1"] - 1.49) > 0.02:
        raise SystemExit(f"stop: the raw scores do not reproduce earlier results: {checks}")

    res = {"raw_checks": checks, "reference": {k: {"files": len(d), "slope_per_ln": round(adjusters[k].b, 3), "per_doubling": round(adjusters[k].b * math.log(2), 3),
                                                  "by_language": d["language"].value_counts().to_dict()} for k, d in (("product", product), ("research", research))}}
    res["raw"] = {"split": raw_split, "rho": within_rho(g, "score"), "v6_size_matched": size_matched(inf)}
    original = e1[e1["version"] == "original"].set_index("id")
    for form in ["score", *FORMS]:
        gains = split_gains(e1, form)
        clean = {r.id: getattr(r, form) - original.loc[r.id, form] for r in t2.itertuples()}
        both = sorted(set(gains) & set(clean))
        t2_diff = mean_ci([clean[i] - gains[i] for i in both])
        if form == "score":
            res["raw"]["cleanup_minus_split"] = t2_diff
            continue
        out = {"G": paired(concordance(inf, form), g_raw), "R": paired(pr_table(r_df, form), r_raw), "X": expert_difference(x_df, form),
               "S": mean_ci(list(gains.values())), "L_rho": within_rho(g, form),
               "v6_size_matched": size_matched(inf.assign(after=inf[form])), "cleanup_minus_split": t2_diff}
        if form == "linear":
            out["reading"] = reading(out["G"], out["R"], out["X"], out["S"], out["L_rho"])
        res[form] = out
    (HERE / "results-size.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
