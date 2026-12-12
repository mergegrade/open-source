#!/usr/bin/env python3
"""E1 analysis (E1-PREREGISTRATION.md): score changes from form-only transforms.

Delta = transform minus original, per file. Bootstrap over files, 2,000 resamples, seed 20261212:
95% percentile intervals, and 90% intervals for the equivalence (TOST) readings.

    uv run --with scipy python3 e1_analyze.py   → results-e1.json, results-e1.md
"""
import csv
import json
import random
from pathlib import Path

from scipy import stats

HERE = Path(__file__).resolve().parent
SEED, RESAMPLES = 20261212, 2000
CRITERIA = ["cohesion", "analysability", "naming", "error_handling", "types", "testability", "comments", "dead_code", "file_length", "unchecked_casts"]


def boot(values: list[float]) -> dict:
    if not values:
        return {"n": 0}
    rng = random.Random(SEED)
    n = len(values)
    means = sorted(sum(rng.choice(values) for _ in range(n)) / n for _ in range(RESAMPLES))
    q = lambda p: round(means[min(RESAMPLES - 1, int(p * RESAMPLES))], 2)  # noqa: E731
    return {"n": n, "mean": round(sum(values) / n, 2), "ci95": [q(0.025), q(0.975)], "ci90": [q(0.05), q(0.95)]}


def crit(row: dict, c: str) -> float | None:
    v = (row.get("criteria") or {}).get(c)
    if isinstance(v, dict):
        v = v.get("score")
    return None if v is None else float(v)


def main() -> None:
    files = {r["id"]: r for r in csv.DictReader(open(HERE / "e1-files.csv"))}
    transforms = list(csv.DictReader(open(HERE / "e1-transforms.csv")))
    s = {}
    for line in open(HERE / "e1-scores.jsonl"):
        r = json.loads(line)
        if r.get("status") == "scored" and r.get("score") is not None:
            s[(r["id"], r["version"])] = r
    out: dict = {"files": len(files), "scored_versions": len(s)}
    out["transform_status"] = {t: {} for t in ("N1", "N2", "S1", "P1")}
    for t in transforms:
        d = out["transform_status"][t["transform"]]
        d[t["status"]] = d.get(t["status"], 0) + 1

    def deltas(version: str, ids=None) -> dict[str, float]:
        res = {}
        for fid in files:
            if ids is not None and fid not in ids:
                continue
            if (fid, "original") in s and (fid, version) in s:
                res[fid] = s[(fid, version)]["score"] - s[(fid, "original")]["score"]
        return res

    def weighted(ids=None) -> dict[str, float]:
        res = {}
        for fid in files:
            if ids is not None and fid not in ids:
                continue
            o, m, p = s.get((fid, "original")), s.get((fid, "S1_main")), s.get((fid, "S1_part"))
            if o and m and p and m.get("lines") and p.get("lines"):
                w = (m["score"] * m["lines"] + p["score"] * p["lines"]) / (m["lines"] + p["lines"])
                res[fid] = w - o["score"]
        return res

    table = {v: boot(list(deltas(v).values())) for v in ("N1", "N2", "S1_main", "S1_part", "P1")}
    table["S1_weighted"] = boot(list(weighted().values()))
    out["delta"] = table

    p1, n1, n2, sm, sw = table["P1"], table["N1"], table["N2"], table["S1_main"], table["S1_weighted"]
    within = lambda b, lo, hi: b.get("n", 0) > 0 and b["ci90"][0] > lo and b["ci90"][1] < hi  # noqa: E731
    readings = {
        "validity_P1": bool(p1.get("n") and p1["mean"] <= -5 and p1["ci95"][1] < -2),
        "neutral_N1": within(n1, -1, 1),
        "neutral_N2": within(n2, -1, 1),
        "S1_main_up": bool(sm.get("n") and sm["mean"] > 2 and sm["ci95"][0] > 0),
        "S1_weighted_within_1": within(sw, -1, 1),
        "S1_main_within_1": within(sm, -1, 1),
    }
    if not readings["validity_P1"]:
        verdict = "invalid: the positive control did not lower the score enough; the check cannot detect change"
    elif readings["S1_main_up"] and readings["S1_weighted_within_1"]:
        verdict = "H2 supported: moving code alone raises the file score"
    elif readings["S1_main_within_1"]:
        verdict = "H2 refuted: moving code does not change the file score"
    else:
        verdict = "inconclusive"
    out["readings"] = readings
    out["verdict"] = verdict

    # Secondary: per-criterion deltas for S1_main and P1; line reduction vs S1_main delta; by language.
    out["criteria_delta"] = {}
    for v in ("S1_main", "P1", "N1", "N2"):
        out["criteria_delta"][v] = {}
        for c in CRITERIA:
            vals = [crit(s[(f, v)], c) - crit(s[(f, "original")], c) for f in files
                    if (f, v) in s and (f, "original") in s and crit(s[(f, v)], c) is not None and crit(s[(f, "original")], c) is not None]
            out["criteria_delta"][v][c] = boot(vals)
    d = deltas("S1_main")
    red = {f: s[(f, "original")]["lines"] - s[(f, "S1_main")]["lines"] for f in d}
    if len(d) >= 3:
        rho = stats.spearmanr([red[f] for f in d], [d[f] for f in d])
        out["S1_line_reduction_vs_delta_spearman"] = {"rho": round(float(rho.statistic), 3), "p": round(float(rho.pvalue), 4), "n": len(d)}
    out["by_language"] = {}
    for lang in sorted({f["language"] for f in files.values()}):
        ids = {k for k, f in files.items() if f["language"] == lang}
        out["by_language"][lang] = {v: boot(list(deltas(v, ids).values())) for v in ("N1", "N2", "S1_main", "P1")}
        out["by_language"][lang]["S1_weighted"] = boot(list(weighted(ids).values()))
    out["input_tokens"] = sum(r.get("inputTokens") or 0 for r in (json.loads(l) for l in open(HERE / "e1-scores.jsonl")))
    out["cost_usd"] = round(out["input_tokens"] * 2.74 / 11_400_000, 2)
    (HERE / "results-e1.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("delta", "readings", "verdict", "transform_status", "cost_usd")}, indent=1))


if __name__ == "__main__":
    main()
