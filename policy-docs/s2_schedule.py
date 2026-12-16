"""S2 (PREREGISTRATION-S2.md): the order of the runs.

  python3 s2_schedule.py   → s2-schedule.csv (seq, block, task, arm)

Two blocks. "day": two tasks of each repository, drawn with the seed, each run again in S1's arms N
and C under the names N2 and C2, to see whether a run on this day behaves like a run on S1's day.
"main": every S1 task in the two new arms, G and GT, repositories one after another as in S1, tasks
in a seeded order, a task's two arms together in a seeded order.
"""
import csv
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261223
DAY_PER_REPO = 2
DAY_ARMS = ("N2", "C2")
MAIN_ARMS = ("G", "GT")
FIELDS = ["seq", "block", "task", "arm"]


def by_repo(tasks):
    """{repo: [task, …]} in the order the repositories first appear."""
    out = {}
    for task in tasks:
        out.setdefault(task["repo"], []).append(task["task"])
    return out


def schedule_rows(tasks, seed=SEED):
    rnd = random.Random(seed)
    rows = []
    for mine in by_repo(tasks).values():
        for task in sorted(rnd.sample(sorted(mine), min(DAY_PER_REPO, len(mine)))):
            rows += [("day", task, arm) for arm in rnd.sample(DAY_ARMS, len(DAY_ARMS))]
    for mine in by_repo(tasks).values():
        order = sorted(mine)
        rnd.shuffle(order)
        for task in order:
            rows += [("main", task, arm) for arm in rnd.sample(MAIN_ARMS, len(MAIN_ARMS))]
    return [{"seq": i, "block": block, "task": task, "arm": arm} for i, (block, task, arm) in enumerate(rows, 1)]


def main():
    tasks = list(csv.DictReader((HERE / "s1-tasks.csv").open()))
    with (HERE / "s2-schedule.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(schedule_rows(tasks))


if __name__ == "__main__":
    main()
