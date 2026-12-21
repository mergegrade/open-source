# Writes the run plans with neutral ids (so worktree paths say nothing about the study).
# usage: python3 make_plan.py pilot            -> pilot.csv (C0 once per task)
#        python3 make_plan.py main va,vb,...   -> main.csv (C0, P, I, G twice per kept task; rep 1 for all before rep 2)
import csv, random, sys, string
rng = random.Random(20261221)
def ids(n, taken):
    out = []
    while len(out) < n:
        s = rng.choice(string.ascii_lowercase) + rng.choice(string.ascii_lowercase + string.digits) + rng.choice(string.ascii_lowercase)
        if s not in taken: taken.add(s); out.append(s)
    return out
taken = set()
mode = sys.argv[1]
if mode == "pilot":
    tasks = ["va", "vb", "vc", "vd", "ve"]
    rows = [(i, t, "C0") for i, t in zip(ids(5, taken), tasks)]
    name = "pilot.csv"
else:
    ids(5, taken)  # same sequence as the pilot, so main ids never repeat pilot ids
    tasks = sys.argv[2].split(",")
    rows = []
    for rep in (1, 2):
        cells = [(t, a) for t in tasks for a in ("C0", "P", "I", "G")]
        rng.shuffle(cells)
        rows += [(i, t, a) for i, (t, a) in zip(ids(len(cells), taken), cells)]
    name = "main.csv"
with open(name, "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["id", "task", "arm"]); w.writerows(rows)
print(f"{name}: {len(rows)} runs")
