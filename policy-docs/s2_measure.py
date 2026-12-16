"""S2 (PREREGISTRATION-S2.md): the blind pair reading of task changes.

  python3 s2_measure.py draw DATA              → s2-pair-items.csv
  python3 s2_measure.py read DATA [LABELLER]   → s2-pair-<labeller>.csv, s2-pair-calls-<labeller>.csv

DATA is the run folder on the Mac mini. The task change of S1's arms N and C is
DATA/s1-runs/<task>-<arm>/task.patch (the runs of 15 December, read again); that of S2's arms G and
GT is DATA/s2-runs/<task>-<arm>/task.patch. The prompt (s1-pair-prompt.md), the labellers and the
way Aside sees a pair the other way round are S1's. What differs from S1: which version stands
first is balanced, not drawn pair by pair (S1's draw came out 18 to 12, and one labeller leaned to
the version shown second).
"""
import csv
import random
import subprocess
import sys
import time
from pathlib import Path

import h25_check
import h25_measure as h25
import s1_measure as s1

HERE = Path(__file__).resolve().parent
SEED = 20261223
COMPARISONS = {"C-G": ("C", "G"), "C-GT": ("C", "GT"), "G-N": ("G", "N"), "GT-N": ("GT", "N")}
FOLDER = {"N": "s1-runs", "C": "s1-runs", "G": "s2-runs", "GT": "s2-runs"}
RUNS_FILE = {"N": "s1-runs.csv", "C": "s1-runs.csv", "G": "s2-runs.csv", "GT": "s2-runs.csv"}
ITEM_FIELDS = ["item", "task", "comparison", "first", "second"]


def write_csv(name, fields, rows):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def patch_path(data, task, arm):
    return Path(data) / FOLDER[arm] / f"{task}-{arm}" / "task.patch"


def arm_runs(read=h25.read_csv):
    """The rows of the four read arms, each from the file its runs are in."""
    rows = []
    for name in sorted(set(RUNS_FILE.values())):
        rows += [row for row in read(HERE / name) if RUNS_FILE.get(row["arm"]) == name]
    return rows


def pair_order(runs, has_patch, repo_of, seed=SEED):
    """Pairs whose two task runs ran and left a change. Within a comparison the side that Claude
    Code and the outside labeller see as A alternates from pair to pair, repository by repository,
    after a seeded shuffle of each repository's tasks and a seeded choice of who leads: each side
    is first in half of a comparison's pairs (one more or less when the number is odd), and in
    half of each repository's. The items are then shuffled."""
    ran = {(row["task"], row["arm"]) for row in runs if row["status"] in s1.RAN and has_patch(row["task"], row["arm"])}
    rnd = random.Random(seed)
    pairs = []
    for name, (x, y) in COMPARISONS.items():
        x_first = rnd.random() < 0.5
        for repo in sorted(set(repo_of.values())):
            tasks = sorted(task for task in repo_of if repo_of[task] == repo and (task, x) in ran and (task, y) in ran)
            rnd.shuffle(tasks)
            for task in tasks:
                first, second = (x, y) if x_first else (y, x)
                pairs.append({"task": task, "comparison": name, "first": first, "second": second})
                x_first = not x_first
    rnd.shuffle(pairs)
    return [{"item": i, **pair} for i, pair in enumerate(pairs, 1)]


def draw(data):
    def has_patch(task, arm):
        path = patch_path(data, task, arm)
        return path.exists() and bool(path.read_text(errors="replace").strip())

    repo_of = {task["task"]: task["repo"] for task in h25.read_csv(HERE / "s1-tasks.csv")}
    write_csv("s2-pair-items.csv", ITEM_FIELDS, pair_order(arm_runs(), has_patch, repo_of))


def ask_aside(prompt, item):
    done = subprocess.run(["aside", "exec", "--agent", "claude-code", "--model", s1.ASIDE_MODEL, "--title", f"S2 pair {item}", "--timeout", "30m", prompt],
                          capture_output=True, text=True, timeout=2400, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"aside exited {done.returncode}: {done.stderr[:200]}")
    return done.stdout, 0.0


CALLS = {"claude": h25.ask_claude, "aside": ask_aside, "codex": h25_check.ask_codex}


def asked_twice(labeller, item, prompt):
    """The parsed answer, asking once more when a reply does not parse; None after two failures."""
    for _ in range(2):
        started, cost, parsed = time.time(), 0.0, None
        try:
            reply, cost = CALLS[labeller](prompt, item)
            parsed = h25.parse_better(reply)
        except (RuntimeError, subprocess.TimeoutExpired, ValueError, OSError) as error:
            print(labeller, item, "failed:", str(error)[:200], flush=True)
        rows = h25.read_csv(HERE / f"s2-pair-calls-{labeller}.csv")
        rows.append({"labeller": labeller, "model": s1.MODELS[labeller], "item": item, "seconds": round(time.time() - started),
                     "cost_usd": cost, "status": "ok" if parsed is not None else "failed"})
        write_csv(f"s2-pair-calls-{labeller}.csv", s1.CALL_FIELDS, rows)
        if parsed is not None:
            return parsed
    return None


def read_item(labeller, item, data, instructions):
    """(better arm or "same", raw answer, reason, clipped) or None."""
    arm_a, arm_b = s1.sides(item, labeller)
    diff_a, diff_b = (patch_path(data, item["task"], arm).read_text(errors="replace") for arm in (arm_a, arm_b))
    if diff_a == diff_b:  # nothing to compare: recorded without a call
        return "same", "identical", "identical diffs", 0
    task_text = (Path(data) / "s1-runs" / f"{item['task']}-N" / "task-prompt.txt").read_text(errors="replace")
    parsed = asked_twice(labeller, item["item"], s1.pair_prompt(instructions, task_text, diff_a, diff_b))
    if parsed is None:
        return None
    return {"A": arm_a, "B": arm_b, "same": "same"}[parsed[0]], parsed[0], parsed[1], int(max(len(diff_a), len(diff_b)) > s1.MAX_DIFF)


def read_with(labeller, data):
    target = f"s2-pair-{labeller}.csv"
    rows = [row for row in h25.read_csv(HERE / target) if row["status"] == "ok"]
    done = {row["item"] for row in rows}
    instructions = (HERE / "s1-pair-prompt.md").read_text().strip()
    for item in h25.read_csv(HERE / "s2-pair-items.csv"):
        if item["item"] in done:
            continue
        result = read_item(labeller, item, data, instructions)
        if result is None:
            rows.append({"item": item["item"], "better": "", "raw": "", "reason": "", "clipped": "", "status": "failed"})
        else:
            better, raw, reason, clipped = result
            rows.append({"item": item["item"], "better": better, "raw": raw, "reason": reason, "clipped": clipped, "status": "ok"})
        write_csv(target, s1.READ_FIELDS, rows)
        print(labeller, "pair", item["item"], rows[-1]["status"], flush=True)


def main():
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "draw":
        return draw(Path(args[1]).expanduser())
    if len(args) in (2, 3) and args[0] == "read" and (len(args) == 2 or args[2] in CALLS):
        for labeller in args[2:] or CALLS:
            read_with(labeller, Path(args[1]).expanduser())
        return None
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
