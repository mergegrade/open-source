"""Draw the 100 files for JITTER-PREREGISTRATION.md (no score is read). python3 jitter_pick.py"""
import csv, json, random
from collections import defaultdict
runs = list(csv.DictReader(open("v6-runs.csv")))
status = {json.loads(l)["key"]: json.loads(l)["status"] for l in open("v6-scores.jsonl")}
pool = [r for r in runs if status.get(f"after:{r['model_id']}:{r['task_id']}") == "scored"]
def band(n):
    n = int(n)
    return "a<200" if n < 200 else "b200-399" if n < 400 else "c400-699" if n < 700 else "d700+"
rng = random.Random(20261217)
picked = []
for b in ["a<200", "b200-399", "c400-699", "d700+"]:
    rows = sorted((r for r in pool if band(r["after_lines"]) == b), key=lambda r: (r["model_id"], r["task_id"]))
    by = defaultdict(list)
    for r in rows: by[r["language"]].append(r)
    quota = {l: 25 * len(v) / len(rows) for l, v in by.items()}
    take = {l: int(q) for l, q in quota.items()}
    for l in sorted(quota, key=lambda l: quota[l] - take[l], reverse=True)[: 25 - sum(take.values())]: take[l] += 1
    for l in sorted(by):
        for r in rng.sample(by[l], take[l]): picked.append({**r, "band": b})
with open("jitter-files.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["model_id", "task_id", "reviewed_file", "language", "after_lines", "band"])
    for r in picked: w.writerow([r["model_id"], r["task_id"], r["reviewed_file"], r["language"], r["after_lines"], r["band"]])
print(len(picked), {b: sum(p["band"] == b for p in picked) for b in ["a<200", "b200-399", "c400-699", "d700+"]})
