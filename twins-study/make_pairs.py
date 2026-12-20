# Blind pairs after the main run: for each task, the k-th C0 run against the k-th T1 run and the k-th T2 run
# (k in plan order). X/Y sides are shuffled with a fixed seed; the key goes to pairs-key.csv, opened only after judging.
# usage: python3 make_pairs.py main.csv <logs> <outdir>
import csv, random, sys, pathlib
plan, logs, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
runs = {}
for row in csv.DictReader(open(plan)):
    if (logs / f"{row['id']}.status").exists():
        runs.setdefault((row["task"], row["arm"]), []).append(row["id"])
rng = random.Random(20261221)
study = pathlib.Path(__file__).parent
tmpl = (study / "judge-prompt.md").read_text()
key = [("pair", "task", "treat_arm", "X", "Y", "c0_id", "treat_id")]
n = 0
for task in sorted({t for t, _ in runs}):
    for arm in ("T1", "T2"):
        for c, t in zip(runs.get((task, "C0"), []), runs.get((task, arm), [])):
            n += 1
            x, y = (c, t) if rng.random() < 0.5 else (t, c)
            pid = f"j{n:02d}"
            spec = (study / "tasks" / f"{task}.md").read_text().strip()
            text = tmpl.replace("{{TASK}}", spec).replace("{{X}}", (logs / f"{x}.diff").read_text()).replace("{{Y}}", (logs / f"{y}.diff").read_text())
            (out / f"{pid}.md").write_text(text)
            key.append((pid, task, arm, "C0" if x == c else arm, "C0" if y == c else arm, c, t))
with open(out.parent / "pairs-key.csv", "w", newline="") as f:  # outside the folder the judge reads
    csv.writer(f).writerows(key)
print(f"{n} pairs")
