# Amendment 1 blind pairs: k-th T3 run against the k-th T1 run and the k-th C0 run of the same task
# (plan order: main.csv for C0/T1, t3.csv for T3). Seed 20261223. Key written next to <outdir>, not inside it.
# usage: python3 make_pairs_t3.py main.csv t3.csv <logs> <outdir>
import csv, random, sys, pathlib
main, t3, logs, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)
runs = {}
for plan in (main, t3):
    for row in csv.DictReader(open(plan)):
        if (logs / f"{row['id']}.status").exists():
            runs.setdefault((row["task"], row["arm"]), []).append(row["id"])
rng = random.Random(20261223)
study = pathlib.Path(__file__).parent
tmpl = (study / "judge-prompt.md").read_text()
key = [("pair", "task", "other_arm", "X", "Y", "t3_id", "other_id")]
n = 0
for task in sorted({t for t, _ in runs}):
    for other in ("T1", "C0"):
        for a, b in zip(runs.get((task, "T3"), []), runs.get((task, other), [])):
            n += 1
            x, y = (a, b) if rng.random() < 0.5 else (b, a)
            pid = f"k{n:02d}"
            spec = (study / "tasks" / f"{task}.md").read_text().strip()
            (out / f"{pid}.md").write_text(tmpl.replace("{{TASK}}", spec).replace("{{X}}", (logs / f"{x}.diff").read_text()).replace("{{Y}}", (logs / f"{y}.diff").read_text()))
            key.append((pid, task, other, "T3" if x == a else other, "T3" if y == a else other, a, b))
with open(out.parent / "pairs-key-t3.csv", "w", newline="") as f:
    csv.writer(f).writerows(key)
print(f"{n} pairs")
