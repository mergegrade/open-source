#!/usr/bin/env python3
"""JITTER-PREREGISTRATION.md analysis.  python3 jitter_analyze.py → results-jitter.json"""
import csv, json, random, statistics as st
from collections import defaultdict
from itertools import combinations

rows = [json.loads(l) for l in open("jitter-scores.jsonl")]
by = defaultdict(list)
for r in rows:
    if r.get("status") == "scored":
        by[r["key"].rsplit(":", 1)[0]].append(r)
files = {f"{r['model_id']}:{r['task_id']}": r for r in csv.DictReader(open("jitter-files.csv"))}
stored = {r["key"][len("after:"):]: r for r in map(json.loads, open("v6-scores.jsonl")) if r["key"].startswith("after:")}
full = {k: v for k, v in by.items() if len(v) == 3}
rng = random.Random(20261217)


def boot(vals):
    b = sorted(st.mean(rng.choices(vals, k=len(vals))) for _ in range(2000))
    return [round(b[50], 3), round(b[1949], 3)]


sds = {k: st.stdev([x["score"] for x in v]) for k, v in full.items()}
rngs = {k: max(x["score"] for x in v) - min(x["score"] for x in v) for k, v in full.items()}
pooled_sd = (sum(sd ** 2 for sd in sds.values()) / len(sds)) ** 0.5
pairs = [abs(a["score"] - b["score"]) for v in full.values() for a, b in combinations(v, 2)]
out = {
    "files": len(full),
    "mean_sd": round(st.mean(sds.values()), 3), "mean_sd_ci": boot(list(sds.values())),
    "mean_range": round(st.mean(rngs.values()), 3),
    "pooled_sd": round(pooled_sd, 3), "repeatability_limit": round(2.77 * pooled_sd, 3),
    "share_pairs_over_0_5": round(sum(d > 0.5 for d in pairs) / len(pairs), 3),
    "share_files_straddling_85": round(sum(min(x["score"] for x in v) < 85 <= max(x["score"] for x in v) for v in full.values()) / len(full), 3),
    "identical_all_three": sum(r == 0 for r in rngs.values()),
}
out["by_band"] = {b: {"files": len(ks), "mean_sd": round(st.mean(sds[k] for k in ks), 3), "mean_range": round(st.mean(rngs[k] for k in ks), 3)}
                  for b in sorted({f["band"] for f in files.values()}) for ks in [[k for k in full if files[k]["band"] == b]] if ks}
crit = defaultdict(list)
for v in full.values():
    for c in v[0].get("criteria", {}):
        crit[c].append(st.stdev([x["criteria"][c] for x in v]))
out["per_criterion_mean_sd_1to5"] = {c: round(st.mean(s), 3) for c, s in crit.items()}
diffs = [abs(st.mean(x["score"] for x in v) - stored[k]["score"]) for k, v in full.items() if k in stored and stored[k].get("score") is not None]
out["stored_v6_vs_mean_of_repeats_mean_abs_diff"] = round(st.mean(diffs), 3) if diffs else None
json.dump(out, open("results-jitter.json", "w"), indent=1)
print(json.dumps(out, indent=1))
