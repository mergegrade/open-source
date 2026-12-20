# Verdict for the twins replication, rules fixed in PREREGISTRATION.md.
# usage: python3 analyze.py main.csv <logs> [judgements.csv pairs-key.csv]
#   judgements.csv: pair,winner,confidence (winner X|Y|tie as the judge wrote it)
import csv, json, sys, statistics as st, pathlib
from math import comb
plan, logs = sys.argv[1], pathlib.Path(sys.argv[2])
rows = []
for r in csv.DictReader(open(plan)):
    s = logs / f"{r['id']}.status"
    if not s.exists(): continue
    status = dict(kv.split("=") for kv in s.read_text().split())
    g = json.loads((logs / f"{r['id']}.grade.json").read_text())
    cost = tokens = 0
    stream = (logs / f"{r['id']}.stream.jsonl").read_text(errors="ignore")
    for line in stream.splitlines():
        if line.startswith('{"type":"result"'):
            j = json.loads(line); cost = j.get("total_cost_usd") or 0
            u = j.get("usage") or {}; tokens = sum(u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    left = [l for l in (logs / f"{r['id']}.twins-end.txt").read_text().splitlines() if " at src/" in l]
    rows.append(dict(id=r["id"], task=r["task"], arm=r["arm"], score=g["score"], added=g["addedLines"], secs=int(status["secs"]),
                     ok=status["tsc"] == "0" and status["test"] == "0", hooks=int(status["hooks"]), cost=cost, tokens=tokens,
                     ran_twins="node tools/twins.mjs" in stream, twins_left=len(left)))
def arm(a): return [r for r in rows if r["arm"] == a]
def sign_p(wins, losses):  # two-sided exact sign test
    n = wins + losses
    if n == 0: return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(wins, losses) + 1)) / 2 ** n)
print("arm  n  mean_score  pass  median_secs  median_cost  median_added  twins_left  manip")
for a in ("C0", "T1", "T2"):
    R = arm(a)
    if not R: continue
    manip = sum(r["ran_twins"] for r in R) if a == "T1" else sum(r["hooks"] > 0 for r in R) if a == "T2" else "-"
    print(f"{a}  {len(R)}  {st.mean(r['score'] for r in R):.2f}  {sum(r['ok'] for r in R)}/{len(R)}  {st.median(r['secs'] for r in R)}  "
          f"{st.median(r['cost'] for r in R):.2f}  {st.median(r['added'] for r in R)}  {sum(r['twins_left'] for r in R)}  {manip}")
judge = {}
if len(sys.argv) > 4:
    key = {k["pair"]: k for k in csv.DictReader(open(sys.argv[4]))}
    for j in csv.DictReader(open(sys.argv[3])):
        k = key[j["pair"]]; side = j["winner"].strip()
        judge.setdefault(k["treat_arm"], []).append("tie" if side == "tie" else k[side])
c0 = arm("C0")
for a in ("T1", "T2"):
    T = arm(a)
    if not T or not c0: continue
    diff = st.mean(r["score"] for r in T) - st.mean(r["score"] for r in c0)
    w = l = 0  # secondary: k-th C0 run against k-th treated run per task, plan order
    for task in sorted({r["task"] for r in c0}):
        for c, t in zip([r for r in c0 if r["task"] == task], [r for r in T if r["task"] == task]):
            w += t["score"] > c["score"]; l += t["score"] < c["score"]
    manip_n = sum(r["ran_twins"] for r in T) if a == "T1" else sum(r["hooks"] > 0 for r in T)
    manip_ok = manip_n >= 0.8 * len(T)
    j = judge.get(a, []); favoured = sum(x == a for x in j)
    c1 = diff >= 0.2
    c2 = bool(j) and favoured > len(j) / 2
    c3 = sum(r["ok"] for r in T) >= sum(r["ok"] for r in c0) - 1 and st.median(r["secs"] for r in T) <= 1.3 * st.median(r["secs"] for r in c0)
    verdict = "no verdict (manipulation check failed)" if not manip_ok else "replicated" if (c1 and c2 and c3) else "not replicated"
    print(f"\n{a} vs C0: score diff {diff:+.2f} (needs >= 0.20: {c1}); judge {favoured}/{len(j)} favour {a} "
          f"(C0 {sum(x == 'C0' for x in j)}, tie {sum(x == 'tie' for x in j)}; majority: {c2}); tests/time not worse: {c3}; "
          f"manipulation {manip_n}/{len(T)}; secondary sign test {w}:{l} p={sign_p(w, l):.3f}\n  -> {verdict}")
with open(logs / "summary.json", "w") as f: json.dump(rows, f, indent=1)
