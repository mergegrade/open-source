# Blind pairs after the main run: per task, the k-th run of one arm against the k-th run of another (plan order).
# Pairs: C0-P, C0-I, C0-G, I-G. X/Y sides are shuffled with a fixed seed; the key goes beside (not inside) the folder
# the judge reads and is opened only after judging.
# usage: python3 make_pairs.py main.csv <logs> <outdir>
import csv, random, sys, pathlib
plan, logs, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
runs = {}
for row in csv.DictReader(open(plan)):
    if (logs / f"{row['id']}.status").exists():
        runs.setdefault((row["task"], row["arm"]), []).append(row["id"])
rng = random.Random(20261222)
study = pathlib.Path(__file__).parent
tmpl = (study / "judge-prompt.md").read_text()
key = [("pair", "task", "a_arm", "b_arm", "X", "Y", "a_id", "b_id")]
n = 0
for task in sorted({t for t, _ in runs}):
    spec = (study / "tasks" / f"{task}.md").read_text().strip()
    for a, b in (("C0", "P"), ("C0", "I"), ("C0", "G"), ("I", "G")):
        for ra, rb in zip(runs.get((task, a), []), runs.get((task, b), [])):
            n += 1
            x, y = (ra, rb) if rng.random() < 0.5 else (rb, ra)
            pid = f"j{n:02d}"
            text = tmpl.replace("{{TASK}}", spec).replace("{{X}}", (logs / f"{x}.diff").read_text()).replace("{{Y}}", (logs / f"{y}.diff").read_text())
            (out / f"{pid}.md").write_text(text)
            key.append((pid, task, a, b, a if x == ra else b, a if y == ra else b, ra, rb))
with open(out.parent / "pairs-key.csv", "w", newline="") as f:
    csv.writer(f).writerows(key)
print(f"{n} pairs")
