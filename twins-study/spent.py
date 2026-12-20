# Sum of total_cost_usd over finished runs' stream logs (list price equivalent).
import glob, json, sys
total = 0.0
for f in glob.glob(f"{sys.argv[1]}/*.stream.jsonl"):
    for line in open(f, errors="ignore"):
        if '"type":"result"' in line.replace(" ", ""):
            try: total += float(json.loads(line).get("total_cost_usd") or 0)
            except Exception: pass
print(f"{total:.2f}")
