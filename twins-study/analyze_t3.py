# Amendment 1 verdict. usage: python3 analyze_t3.py main.csv t3.csv <logs> judgements-t3.csv pairs-key-t3.csv
import csv, json, sys, statistics as st, pathlib
main, t3, logs = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
rows = []
for plan in (main, t3):
    for r in csv.DictReader(open(plan)):
        s = logs / f"{r['id']}.status"
        if not s.exists(): continue
        status = dict(kv.split("=") for kv in s.read_text().split())
        g = json.loads((logs / f"{r['id']}.grade.json").read_text())
        stream = (logs / f"{r['id']}.stream.jsonl").read_text(errors="ignore")
        rows.append(dict(id=r["id"], task=r["task"], arm=r["arm"], score=g["score"], added=g["addedLines"], secs=int(status["secs"]),
                         ok=status["tsc"] == "0" and status["test"] == "0", ran_tool="tools/twins.mjs" in stream))
arm = lambda a: [r for r in rows if r["arm"] == a]
mean = lambda R: st.mean(r["score"] for r in R)
for a in ("C0", "T1", "T3"):
    R = arm(a); print(f"{a} n={len(R)} mean={mean(R):.2f} pass={sum(r['ok'] for r in R)}/{len(R)} median_secs={st.median(r['secs'] for r in R)} median_added={st.median(r['added'] for r in R)}")
key = {k["pair"]: k for k in csv.DictReader(open(sys.argv[5]))}
won = {"T1": [], "C0": []}
for j in csv.DictReader(open(sys.argv[4])):
    k = key[j["pair"]]; side = j["winner"].strip()
    won[k["other_arm"]].append("tie" if side == "tie" else k[side])
C0, T1, T3 = arm("C0"), arm("T1"), arm("T3")
# A: does T3 (instruction, no tool) replicate against C0 by the original three criteria?
a1 = mean(T3) - mean(C0) >= 0.2
a2 = sum(x == "T3" for x in won["C0"]) > len(won["C0"]) / 2
a3 = sum(r["ok"] for r in T3) >= sum(r["ok"] for r in C0) - 1 and st.median(r["secs"] for r in T3) <= 1.3 * st.median(r["secs"] for r in C0)
# B: does the tool add over the instruction? T1 - T3 >= 0.2 and the judge favours T1 in more than half of T1-T3 pairs.
b1 = mean(T1) - mean(T3) >= 0.2
b2 = sum(x == "T1" for x in won["T1"]) > len(won["T1"]) / 2
print(f"T3 vs C0: diff {mean(T3)-mean(C0):+.2f} ({a1}); judge T3 {sum(x=='T3' for x in won['C0'])}/{len(won['C0'])} ({a2}); tests/time ({a3})")
print(f"T1 vs T3: diff {mean(T1)-mean(T3):+.2f} ({b1}); judge T1 {sum(x=='T1' for x in won['T1'])}, T3 {sum(x=='T3' for x in won['T1'])}, tie {sum(x=='tie' for x in won['T1'])} ({b2})")
print(f"T3 runs that touched tools/twins.mjs (should be 0): {sum(r['ran_tool'] for r in T3)}")
A = a1 and a2 and a3; B = b1 and b2
print("->", "tool adds beyond the instruction" if B else "instruction alone suffices (tool adds nothing shown)" if A else "inconclusive")
