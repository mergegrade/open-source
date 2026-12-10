"""Write run-order.csv: the 60 attempts of the pilot in the preregistered random order (seed
20261214). Task order is shuffled, then the 10 (run, arm) attempts within each task, so a task's
image can be removed after its block (Amendment 1)."""
import csv, random

TASKS = ["pydantic-13825", "starlette-3671", "sqlglot-9004", "black-5436", "vite-23572", "vue-15857"]
RUNS, ARMS, SEED = 5, ["A", "B"], 20261214


def plan(seed=SEED):
    rng = random.Random(seed)
    tasks = TASKS[:]
    rng.shuffle(tasks)
    rows = []
    for task in tasks:
        block = [(run, arm) for run in range(1, RUNS + 1) for arm in ARMS]
        rng.shuffle(block)
        rows += [{"order": len(rows) + 1 + i, "task": task, "run": r, "arm": a, "id": f"{task}-r{r}-{a}"} for i, (r, a) in enumerate(block)]
    return rows


if __name__ == "__main__":
    rows = plan()
    with open("run-order.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "attempts; task order:", " ".join(dict.fromkeys(r["task"] for r in rows)))
