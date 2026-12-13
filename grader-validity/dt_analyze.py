"""DT analysis (DT-PREREGISTRATION.md): revised dead_code and types anchors against the current ones.

    uv run -q --python 3.12 --with pandas --with numpy --with statsmodels python3 dt_analyze.py <data-v3 dir>
    → results-dt.md, results-dt.json

Primary: for c in {dead_code, types}, rose difference (share of refactors whose c rose minus share
of controls whose c rose) under each rubric; revised − current with a bootstrap CI over refactor
commits (2,000, seed 20261225) at 97.5% per criterion. Guards G1–G4 as preregistered.
"""
import json
import sys

import numpy as np
import pandas as pd

SEED, BOOT = 20261225, 2000
CRITERIA = ["cohesion", "analysability", "naming", "error_handling", "types", "testability", "comments", "dead_code", "file_length", "unchecked_casts"]
TARGETS = ["dead_code", "types"]
OTHERS = ["cohesion", "analysability", "naming", "error_handling", "testability", "comments"]


def jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def change_key(r):
    return f"{r['repo']}@{r['sha']}:{r['path']}"


def pair_table(pairs_csv, scores, set_name, rubrics):
    """One row per (pair, group) with each rubric's before/after total and criteria."""
    pairs = pd.read_csv(pairs_csv, dtype=str)
    s = {(r["key"], r["side"], r["rubric"]): r for r in scores if r["set"] == set_name and r["status"] == "scored"}
    rows = []
    for _, r in pairs.iterrows():
        k = change_key(r)
        row = {"pair": r["pair"], "group": r["group"], "commit": None, "split": r.get("splitOut", "0") == "1"}
        ok = True
        for rb in rubrics:
            b, a = s.get((k, "before", rb)), s.get((k, "after", rb))
            if not b or not a:
                ok = False
                break
            row[f"{rb}:total"] = a["score"] - b["score"]
            for c in CRITERIA:
                row[f"{rb}:{c}"] = a["criteria"][c] - b["criteria"][c]
        if ok:
            rows.append(row)
    df = pd.DataFrame(rows)
    ref = pairs[pairs["group"] == "refactor"].set_index("pair")["sha"]
    df["commit"] = df["pair"].map(ref)
    both = df.groupby("pair")["group"].nunique()
    return df[df["pair"].isin(both[both == 2].index)].reset_index(drop=True)


def rose_diff(df, col):
    up = (df[col].round(2) > 0).astype(float)
    return up[df["group"] == "refactor"].mean() - up[df["group"] == "control"].mean()


def fell_diff(df, col):
    down = (df[col].round(2) < 0).astype(float)
    return down[df["group"] == "refactor"].mean() - down[df["group"] == "control"].mean()


def boot(df, stat, level, seed=SEED):
    commits = df["commit"].unique()
    by = {c: df.index[df["commit"] == c].to_numpy() for c in commits}
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(BOOT):
        idx = np.concatenate([by[c] for c in rng.choice(commits, len(commits))])
        out.append(stat(df.loc[idx]))
    lo, hi = np.percentile(out, [(100 - level) / 2, 100 - (100 - level) / 2])
    return float(stat(df)), float(lo), float(hi)


def guard_v3(scores, v3dir):
    from mi_index import concordance_within, size_quartile

    rev = {r["key"]: r["score"] for r in scores if r["set"] == "v3" and r["rubric"] == "revised" and r["status"] == "scored"}
    rows = [r for r in jsonl("v3-scores.jsonl") if r.get("status") == "scored" and r["file"] in rev]
    df = pd.DataFrame({"file": [r["file"] for r in rows], "project": [r["project"] for r in rows], "lines": [r["lines"] for r in rows],
                       "current": [r["score"] for r in rows], "revised": [rev[r["file"]] for r in rows]})
    labels = pd.read_csv(f"{v3dir}/v3-labels.csv", dtype={"file": str})  # never printed
    df = df.merge(labels[["file", "expert"]], on="file", how="inner").dropna(subset=["expert"]).reset_index(drop=True)
    df["size_q"] = size_quartile(df)
    groups = ["project", "size_q"]
    conc = lambda d, col: (lambda g: g[0] / g[1])(concordance_within(d, col, groups))
    rng = np.random.default_rng(SEED)
    diffs = []
    for _ in range(BOOT):
        s = pd.concat([x.sample(len(x), replace=True, random_state=int(rng.integers(1 << 31))) for _, x in df.groupby("project")])
        diffs.append(conc(s, "revised") - conc(s, "current"))
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    c, r = conc(df, "current"), conc(df, "revised")
    return {"files": len(df), "current": c, "revised": r, "diff": r - c, "lo": float(lo), "hi": float(hi), "holds": bool(lo > -0.02)}


def guard_v4(scores):
    from mi_v4 import pr_counts
    from v4_analyze import file_table, within_pr_concordance

    rev = {r["key"]: r["score"] for r in scores if r["set"] == "v4" and r["rubric"] == "revised" and r["status"] == "scored"}
    files = pd.read_csv("v4-files.csv")
    comments = pd.DataFrame(jsonl("v4-comments.jsonl"))
    labels = pd.DataFrame(jsonl("v4-labels-final.jsonl")).drop_duplicates("id")
    stored = pd.DataFrame(jsonl("v4-scores.jsonl")).drop_duplicates("key")
    df = file_table(files, comments, labels, stored)
    df["current"], df["revised"] = df["score"], df["key"].map(rev)
    missing = int(df["revised"].isna().sum())
    df = df.dropna(subset=["revised"]).reset_index(drop=True)
    ci, ct = pr_counts(df, "revised"), pr_counts(df, "current")
    keys = list(ci)
    gi = np.array([ci[k][0] for k in keys]); gt = np.array([ct[k][0] for k in keys]); n = np.array([ci[k][1] for k in keys])
    idx = np.random.default_rng(SEED).integers(0, len(keys), (BOOT, len(keys)))
    diffs = gi[idx].sum(1) / n[idx].sum(1) - gt[idx].sum(1) / n[idx].sum(1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    c, r = within_pr_concordance(df, "current"), within_pr_concordance(df, "revised")
    return {"files": len(df), "prs": len(keys), "missing_revised": missing, "current": c, "revised": r, "diff": r - c, "lo": float(lo), "hi": float(hi), "holds": bool(lo > -0.03)}


def guard_v1(scores):
    rev = {r["key"]: r["score"] for r in scores if r["set"] == "v1" and r["rubric"] == "revised" and r["status"] == "scored"}
    variants = [k for k in rev if not k.endswith(":O")]
    within = [abs(rev[k] - rev[k.split(":")[0] + ":O"]) <= 2 for k in variants if k.split(":")[0] + ":O" in rev]
    by_kind = {}
    for k in variants:
        o = k.split(":")[0] + ":O"
        if o in rev:
            by_kind.setdefault(k.split(":")[1], []).append(abs(rev[k] - rev[o]))
    share = float(np.mean(within))
    return {"variants": len(within), "within2": int(sum(within)), "share": share, "holds": bool(share >= 0.95),
            "by_kind": {k: {"n": len(v), "mean_abs": float(np.mean(v)), "within2": int(sum(x <= 2 for x in v))} for k, v in sorted(by_kind.items())}}


def reproduction(scores):
    out = {}
    for s in ["check", "v1", "v3", "v4"]:
        rows = [r for r in scores if r["set"] == s and r["rubric"] == "current" and "expected" in r]
        ok = [r for r in rows if r["status"] == "scored" and abs(r["score"] - r["expected"]) <= 0.1 + 1e-9]
        out[s] = (len(ok), len(rows))
    return out


def main(v3dir):
    scores = jsonl("dt-scores.jsonl")
    cost = sum((r.get("inputTokens") or 0) for r in scores) * 0.24e-6
    df = pair_table("dt-pairs.csv", scores, "pairs", ["current", "revised"])
    res = {"pairs": int(df["pair"].nunique()), "commits": int(df.loc[df["group"] == "refactor", "commit"].nunique()), "cost_usd": cost}
    lines = []
    for c in TARGETS + ["total"]:
        level = 97.5 if c in TARGETS else 95.0
        cur, rev = rose_diff(df, f"current:{c}"), rose_diff(df, f"revised:{c}")
        d, lo, hi = boot(df, lambda x: rose_diff(x, f"revised:{c}") - rose_diff(x, f"current:{c}"), level)
        res[c] = {"current": cur, "revised": rev, "diff": d, "lo": lo, "hi": hi, "level": level}
        if c in TARGETS:
            res[c]["reading"] = "better" if lo > 0 else "no gain"
        else:
            res[c]["holds"] = bool(lo > -0.03)
    res["G1"] = res.pop("total")
    res["G2"] = guard_v3(scores, v3dir)
    res["G3"] = guard_v4(scores)
    res["G4"] = guard_v1(scores)
    res["reproduction"] = reproduction(scores)
    guards = all(res[g]["holds"] for g in ["G1", "G2", "G3", "G4"])
    res["guards_hold"] = guards
    # Descriptive
    res["others"] = {c: {"current_mean": float(df[f"current:{c}"].mean()), "revised_mean": float(df[f"revised:{c}"].mean()),
                         "current_rose": rose_diff(df, f"current:{c}"), "revised_rose": rose_diff(df, f"revised:{c}")} for c in OTHERS}
    v2c_cur = {r["key"]: r for r in jsonl("v2c-scores.jsonl")}
    v2c_scores = scores + [{"set": "v2c", "key": k, "side": side, "rubric": "current", "status": v[side]["status"], "score": v[side]["score"], "criteria": v[side]["criteria"]}
                           for k, v in v2c_cur.items() for side in ["before", "after"]]
    v2c = pair_table("v2c-pairs.csv", v2c_scores, "v2c", ["current", "revised"])
    res["v2c"] = {"pairs": int(v2c["pair"].nunique()), **{c: {"current": rose_diff(v2c, f"current:{c}"), "revised": rose_diff(v2c, f"revised:{c}")} for c in TARGETS + ["total"]}} if len(v2c) else {"pairs": 0}

    # Addendum A (791a072): criterion-level change on the new pairs, current rubric only.
    add_seed = 20261226
    res["addendumA"] = {}
    for c in ["analysability", "cohesion"]:
        d, lo, hi = boot(df, lambda x: rose_diff(x, f"current:{c}"), 95.0, add_seed)
        vs, vlo, vhi = boot(df, lambda x: rose_diff(x, f"current:{c}") - rose_diff(x, "current:total"), 95.0, add_seed)
        res["addendumA"][c] = {"rose": d, "lo": lo, "hi": hi, "confirmed": bool(lo > 0), "minus_score": vs, "ms_lo": vlo, "ms_hi": vhi, "larger": bool(vlo > 0)}
    res["addendumA"]["score_rose"] = rose_diff(df, "current:total")
    sec = {}
    for c in [*OTHERS[:0], "cohesion", "analysability", "naming", "error_handling", "types", "testability", "comments", "dead_code", "file_length"]:
        r = boot(df, lambda x: rose_diff(x, f"current:{c}"), 95.0, add_seed)
        f = boot(df, lambda x: fell_diff(x, f"current:{c}"), 95.0, add_seed)
        n = boot(df, lambda x: rose_diff(x, f"current:{c}") - fell_diff(x, f"current:{c}"), 95.0, add_seed)
        sec[c] = {"rose": r, "fell": f, "net": n}
    res["addendumA"]["secondary"] = sec

    pts = lambda x: f"{x * 100:+.1f}"
    p = lambda x: f"{x * 100:.1f}"
    md = [
        "# DT results: revised dead_code and types anchors on new refactor pairs",
        "",
        f"Preregistration: `DT-PREREGISTRATION.md` (approved e577352). Current rubric: mergegrade-app main 81171d0; revised: branch e713e50 "
        f"(rubric 2026-12-13-dt). Both run locally with `wrangler dev`; production was not called. Cost US${cost:.2f} (cap $8).",
        "",
        f"New pairs with both sides scored under both rubrics: {res['pairs']} (refactor commits {res['commits']}).",
        "",
        "## Primary (rose difference = refactor share up − control share up, per criterion)",
        "",
        "| criterion | current | revised | revised − current (CI) | reading |",
        "|---|---|---|---|---|",
        *[f"| {c} | {pts(res[c]['current'])} | {pts(res[c]['revised'])} | {pts(res[c]['diff'])} ({pts(res[c]['lo'])} to {pts(res[c]['hi'])}, {res[c]['level']}%) | **{res[c]['reading']}** |" for c in TARGETS],
        "",
        "Points are percentage points. better: the CI's lower bound above 0.",
        "",
        "## Guards",
        "",
        "| guard | current | revised | revised − current (95% CI) | bar | holds |",
        "|---|---|---|---|---|---|",
        f"| G1 total score, rose difference (new pairs) | {pts(res['G1']['current'])} | {pts(res['G1']['revised'])} | {pts(res['G1']['diff'])} ({pts(res['G1']['lo'])} to {pts(res['G1']['hi'])}) | lower > −3.0 | {'yes' if res['G1']['holds'] else 'no'} |",
        f"| G2 V3 same-size concordance ({res['G2']['files']} Java files) | {res['G2']['current']:.3f} | {res['G2']['revised']:.3f} | {res['G2']['diff']:+.3f} ({res['G2']['lo']:+.3f} to {res['G2']['hi']:+.3f}) | lower > −0.02 | {'yes' if res['G2']['holds'] else 'no'} |",
        f"| G3 V4 within-PR concordance ({res['G3']['files']} files, {res['G3']['prs']} PRs) | {res['G3']['current']:.3f} | {res['G3']['revised']:.3f} | {res['G3']['diff']:+.3f} ({res['G3']['lo']:+.3f} to {res['G3']['hi']:+.3f}) | lower > −0.03 | {'yes' if res['G3']['holds'] else 'no'} |",
        f"| G4 V1 neutral edits within 2 points (revised) | | {res['G4']['within2']}/{res['G4']['variants']} ({p(res['G4']['share'])}%) | | ≥ 95% | {'yes' if res['G4']['holds'] else 'no'} |",
        "",
        f"**Guards: {'all hold' if guards else 'not all hold'}.** G2 and G3 compare the revised scores with the stored V3 and V4 scores; "
        f"the current engine reproduced stored scores within 0.1 on " + ", ".join(f"{k} {a}/{b}" for k, (a, b) in res["reproduction"].items()) + " checked files.",
        "",
        "## Descriptive",
        "",
        "Other criteria on the new pairs (mean change and rose difference, current → revised):",
        "",
        "| criterion | mean change, current | mean change, revised | rose difference, current | rose difference, revised |",
        "|---|---|---|---|---|",
        *[f"| {c} | {v['current_mean']:.3f} | {v['revised_mean']:.3f} | {pts(v['current_rose'])} | {pts(v['revised_rose'])} |" for c, v in res["others"].items()],
        "",
    ]
    if res["v2c"].get("pairs"):
        md += [f"Revised rubric on V2c's {res['v2c']['pairs']} pairs (where the leads came from; not a test): "
               + "; ".join(f"{c} {pts(res['v2c'][c]['current'])} → {pts(res['v2c'][c]['revised'])}" for c in TARGETS + ["total"]) + ".", ""]
    A = res["addendumA"]
    ci = lambda t: f"{pts(t[0])} ({pts(t[1])} to {pts(t[2])})"
    md += ["## Addendum A: criterion-level change (current rubric, new pairs)", "",
           f"Preregistered in DT-PREREGISTRATION.md Addendum A (791a072). Bootstrap over refactor commits (2,000, seed 20261226), 95%. Score rose difference on the same pairs: {pts(A['score_rose'])}.", "",
           "| criterion | rose difference (CI) | A1 confirmed | minus score rose difference (CI) | A2 larger than the score |", "|---|---|---|---|---|",
           *[f"| {c} | {pts(A[c]['rose'])} ({pts(A[c]['lo'])} to {pts(A[c]['hi'])}) | **{'yes' if A[c]['confirmed'] else 'no'}** | {pts(A[c]['minus_score'])} ({pts(A[c]['ms_lo'])} to {pts(A[c]['ms_hi'])}) | **{'yes' if A[c]['larger'] else 'no'}** |" for c in ["analysability", "cohesion"]],
           "", "Secondary (refactor − control, percentage points):", "",
           "| criterion | rose difference (CI) | fell difference (CI) | net difference (CI) |", "|---|---|---|---|",
           *[f"| {c} | {ci(v['rose'])} | {ci(v['fell'])} | {ci(v['net'])} |" for c, v in A["secondary"].items()], "",
           ("Both confirmed → a mock-up of the PR comment with per-criterion changes beside the score, for the user to review before any code."
            if all(A[c]["confirmed"] for c in ["analysability", "cohesion"]) else "Not both confirmed → nothing changes; the total stays the only change shown."), ""]
    better = [c for c in TARGETS if res[c]["reading"] == "better"]
    md += ["## What follows (as preregistered)", "",
           (f"- {', '.join(better)} better and every guard holds → propose a mergegrade-app PR with those anchors and a new RUBRIC_VERSION; the user decides." if better and guards
            else "- Both criteria better but a guard fails → nothing changes; the failing guard is reported above." if len(better) == 2 and not guards
            else f"- {', '.join(better) + ' better, but a guard fails' if better else 'No criterion is better'} → the current anchors stay; the result is recorded."), ""]
    text = "\n".join(md)
    open("results-dt.md", "w").write(text)
    json.dump(res, open("results-dt.json", "w"), indent=1, default=float)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
