"""Check C metrics and verdict (SLOPC-PREREGISTRATION.md).

  python3 -I slopc_analyze.py dev    -> every development configuration, slopc-dev-configs.md
  python3 -I slopc_analyze.py eval   -> the frozen configuration (FROZEN below), slopc-results.md / .json

A configuration: K (embedding candidates kept, by rank), API (also keep the call-overlap candidates), UNITS
(new functions only, or also blocks added inside existing functions). A unit is flagged when one of its kept
pairs has verdict yes and a call that fits the existing signature.
"""
import csv
import json
import math
import sys
from collections import defaultdict

SOURCE_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py", ".java")
NEAR = 10
PARALLEL = 8
FROZEN = None  # set by the freezing amendment: {"K": .., "API": .., "UNITS": ..}
BASE_RATE = 520 / 9283


def rows(path):
    try:
        with open(path, newline="") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - h), min(1.0, c + h))


def line_of(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def pair_id(p):
    import hashlib
    raw = "|".join([p["key"], p["unit"], p["new_path"], p["new_start"], p["cand_path"], p["cand_start"], p["cand_name"]])
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def load(run):
    targets = {r["key"]: r for r in rows(f"slopc-run-{run}-targets.csv")}
    pairs = rows(f"slopc-run-{run}-pairs.csv")
    judged = {}
    for r in rows(f"slopc-judge-{run}.csv"):
        if r["verdict"]:
            judged[r["pair_id"]] = r
    kinds = {r["comment_id"]: r["kind"] for r in rows("slopc-kinds-agreed.csv")}
    split = "dev" if run == "dev" else "eval"
    comments = [r for r in rows("slop1c-labels-agreed.csv") if r["split"] == split and r["class"] == "existing" and r["bot"] != "1"]
    key_of = {}
    for t in rows("slopc-dev-targets.csv" if run == "dev" else "slopc-eval-targets.csv"):
        if t["role"] == "pos":
            key_of[(t["repo"], t["pr"], t["commit"])] = t["key"]
    located = []
    for c in comments:
        k = key_of.get((c["repo"], c["pr"], c["original_commit_id"]))
        ok = k in targets and targets[k]["status"] == "ok"
        if ok and c["path"].endswith(SOURCE_EXT) and line_of(c["line"]) > 0:
            located.append({"key": k, "path": c["path"], "line": line_of(c["line"]), "kind": kinds.get(c["comment_id"], "")})
    return targets, pairs, judged, located


def flags(pairs, judged, cfg):
    """key -> list of flagged units (path, start, end), and key -> judge milliseconds of the kept pairs."""
    flagged, ms = defaultdict(set), defaultdict(list)
    for p in pairs:
        if cfg["UNITS"] == "function" and p["unit"] != "function":
            continue
        kept = (p["emb_rank"] and int(p["emb_rank"]) <= cfg["K"]) or (cfg["API"] and p["api_rank"])
        if not kept:
            continue
        j = judged.get(pair_id(p))
        if j is None:
            continue
        ms[p["key"]].append(int(j["ms"] or 0))
        if j["verdict"] == "yes" and j["call_ok"] == "1":
            flagged[p["key"]].add((p["new_path"], int(p["new_start"]), int(p["new_end"])))
    return flagged, ms


def metrics(targets, pairs, judged, located, cfg):
    flagged, ms = flags(pairs, judged, cfg)
    fn = [c for c in located if c["kind"] == "function"]
    hit = lambda c: any(p == c["path"] and s - NEAR <= c["line"] <= e + NEAR for p, s, e in flagged.get(c["key"], ()))
    loc_k = sum(hit(c) for c in fn)
    all_k = sum(hit(c) for c in located)
    pos_keys = sorted({c["key"] for c in fn})
    pr_k = sum(bool(flagged.get(k)) for k in pos_keys)
    neg = [k for k, t in targets.items() if t["role"] == "neg" and t["status"] == "ok"]
    neg_k = sum(bool(flagged.get(k)) for k in neg)
    loc, neg_rate, pr = wilson(loc_k, len(fn)), wilson(neg_k, len(neg)), wilson(pr_k, len(pos_keys))
    lift = (pr[0] / neg_rate[0]) if neg_rate[0] else float("inf")
    times = []
    for k, t in targets.items():
        if t["status"] != "ok":
            continue
        j = ms.get(k, [])
        judge = max(max(j, default=0), sum(j) / PARALLEL)
        times.append((int(t["ms_embed_new"] or 0) + int(t["ms_query"] or 0) + judge) / 1000)
    times.sort()
    p95 = times[min(len(times) - 1, int(math.ceil(0.95 * len(times))) - 1)] if times else 0
    precision = (pr[0] * BASE_RATE) / (pr[0] * BASE_RATE + neg_rate[0] * (1 - BASE_RATE)) if pr[0] + neg_rate[0] else 0
    return {"cfg": cfg, "loc": (loc_k, len(fn), *loc), "loc_all": (all_k, len(located)), "pr": (pr_k, len(pos_keys), *pr),
            "neg": (neg_k, len(neg), *neg_rate), "lift": lift, "p95_s": p95, "implied_precision": precision,
            "pairs_judged": sum(len(v) for v in ms.values())}


def verdict(m):
    if m["loc"][1] < 30 or m["neg"][1] < 120:
        return "no verdict"
    ok = m["loc"][2] >= 0.30 and m["loc"][3] >= 0.20 and m["neg"][2] <= 0.05 and m["neg"][4] <= 0.08 and m["lift"] >= 5 and m["p95_s"] <= 30
    return "shown" if ok else "not shown"


def fmt(m):
    c = m["cfg"]
    pct = lambda t: f"{t[0]}/{t[1]} = {t[2]:.0%} [{t[3]:.0%}, {t[4]:.0%}]"
    return (f"| K {c['K']}, API {int(c['API'])}, {c['UNITS']} | {pct(m['loc'])} | {m['loc_all'][0]}/{m['loc_all'][1]} | "
            f"{pct(m['pr'])} | {pct(m['neg'])} | {m['lift']:.2f} | {m['p95_s']:.1f} | {m['pairs_judged']} |")


HEAD = "| config | location recall (function) | location (all existing) | PR recall | negative flag rate | lift | p95 s | pairs |\n|---|---|---|---|---|---|---|---|"


def main(run):
    targets, pairs, judged, located = load(run)
    if run == "dev":
        out = [HEAD]
        for units in ("function", "function+block"):
            for api in (False, True):
                for k in (3, 5, 10):
                    out.append(fmt(metrics(targets, pairs, judged, located, {"K": k, "API": api, "UNITS": units})))
        text = "# Check C, development configurations\n\n" + "\n".join(out) + "\n"
        open("slopc-dev-configs.md", "w").write(text)
        print(text)
        return
    if FROZEN is None:
        sys.exit("FROZEN is not set: freeze a configuration by amendment first")
    m = metrics(targets, pairs, judged, located, FROZEN)
    m["verdict"] = verdict(m)
    json.dump(m, open("slopc-results.json", "w"), indent=1)
    text = f"# Check C, evaluation\n\n{HEAD}\n{fmt(m)}\n\nVerdict: **{m['verdict']}**. Implied precision {m['implied_precision']:.0%}.\n"
    open("slopc-results.md", "w").write(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
