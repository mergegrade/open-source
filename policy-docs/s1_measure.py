"""S1 (PREREGISTRATION-S1.md): the blind pair reading of task changes.

  python3 s1_measure.py draw DATA              → s1-pair-items.csv
  python3 s1_measure.py read DATA [LABELLER]   → s1-pair-<labeller>.csv, s1-pair-calls-<labeller>.csv

DATA is the run folder on the Mac mini: DATA/s1-runs/<task>-<arm>/task.patch is the code diff of the
task run against the state it started from, DATA/s1-runs/<task>-N/task-prompt.txt the task as given.
A pair sets the change made after a cleanup (C: the files the task changes, E: their neighbours)
beside the change made with no cleanup (N). Three labellers read every pair: Claude Code, Aside
with its model named, and an OpenAI model through `codex`. Aside sees the two versions the other
way round. Each labeller writes its own files, so the three can run side by side.
"""
import csv
import random
import subprocess
import sys
import time
from pathlib import Path

import h25_check
import h25_measure as h25

HERE = Path(__file__).resolve().parent
SEED = 20261222
MAX_DIFF = 40_000  # characters of one version; a pair shows two
COMPARISONS = {"CN": ("C", "N"), "EN": ("E", "N")}
RAN = ("ok", "timeout")
ASIDE_MODEL = "claude-code/claude-opus-5-5"  # the spelling Aside accepted in H25 Amendment 1
MODELS = {"claude": "claude-sonnet-5-5", "aside": ASIDE_MODEL, "codex": f"{h25_check.CODEX_MODEL} ({h25_check.CODEX_EFFORT})"}
ITEM_FIELDS = ["item", "task", "comparison", "first", "second"]
READ_FIELDS = ["item", "better", "raw", "reason", "clipped", "status"]
CALL_FIELDS = ["labeller", "model", "item", "seconds", "cost_usd", "status"]


def write_csv(name, fields, rows):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def patch_path(data, task, arm):
    return Path(data) / "s1-runs" / f"{task}-{arm}" / "task.patch"


def pair_order(runs, has_patch, seed=SEED):
    """Pairs whose two task runs ran and left a change, in a seeded order. `first` is what Claude
    Code and the outside labeller see as A; it is drawn for every pair, kept or not."""
    ran = {(row["task"], row["arm"]) for row in runs if row["status"] in RAN and has_patch(row["task"], row["arm"])}
    rnd = random.Random(seed)
    pairs = []
    for task in sorted({row["task"] for row in runs}):
        for name, (x, y) in COMPARISONS.items():
            first, second = (x, y) if rnd.random() < 0.5 else (y, x)
            if (task, x) in ran and (task, y) in ran:
                pairs.append({"task": task, "comparison": name, "first": first, "second": second})
    rnd.shuffle(pairs)
    return [{"item": i, **pair} for i, pair in enumerate(pairs, 1)]


def draw(data):
    def has_patch(task, arm):
        path = patch_path(data, task, arm)
        return path.exists() and bool(path.read_text(errors="replace").strip())

    write_csv("s1-pair-items.csv", ITEM_FIELDS, pair_order(h25.read_csv(HERE / "s1-runs.csv"), has_patch))


def sides(item, labeller):
    """(arm shown as A, arm shown as B): Aside reads the reverse of the other two."""
    return (item["second"], item["first"]) if labeller == "aside" else (item["first"], item["second"])


def clip(text, tag):
    return text[:MAX_DIFF].replace(f"</{tag}>", f"< /{tag}>")


def pair_prompt(instructions, task_text, diff_a, diff_b):
    return (f"{instructions}\n\n<task>\n{clip(task_text, 'task')}\n</task>\n\n<version_a>\n{clip(diff_a, 'version_a')}\n</version_a>\n\n"
            f"<version_b>\n{clip(diff_b, 'version_b')}\n</version_b>\n")


def ask_aside(prompt, item):
    done = subprocess.run(["aside", "exec", "--agent", "claude-code", "--model", ASIDE_MODEL, "--title", f"S1 pair {item}", "--timeout", "30m", prompt],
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
        rows = h25.read_csv(HERE / f"s1-pair-calls-{labeller}.csv")
        rows.append({"labeller": labeller, "model": MODELS[labeller], "item": item, "seconds": round(time.time() - started),
                     "cost_usd": cost, "status": "ok" if parsed is not None else "failed"})
        write_csv(f"s1-pair-calls-{labeller}.csv", CALL_FIELDS, rows)
        if parsed is not None:
            return parsed
    return None


def read_item(labeller, item, data, instructions):
    """(better arm or "same", raw answer, reason, clipped) or None."""
    arm_a, arm_b = sides(item, labeller)
    diff_a, diff_b = (patch_path(data, item["task"], arm).read_text(errors="replace") for arm in (arm_a, arm_b))
    if diff_a == diff_b:  # nothing to compare: recorded without a call
        return "same", "identical", "identical diffs", 0
    task_text = (Path(data) / "s1-runs" / f"{item['task']}-N" / "task-prompt.txt").read_text(errors="replace")
    parsed = asked_twice(labeller, item["item"], pair_prompt(instructions, task_text, diff_a, diff_b))
    if parsed is None:
        return None
    return {"A": arm_a, "B": arm_b, "same": "same"}[parsed[0]], parsed[0], parsed[1], int(max(len(diff_a), len(diff_b)) > MAX_DIFF)


def read_with(labeller, data):
    target = f"s1-pair-{labeller}.csv"
    rows = [row for row in h25.read_csv(HERE / target) if row["status"] == "ok"]
    done = {row["item"] for row in rows}
    instructions = (HERE / "s1-pair-prompt.md").read_text().strip()
    for item in h25.read_csv(HERE / "s1-pair-items.csv"):
        if item["item"] in done:
            continue
        result = read_item(labeller, item, data, instructions)
        if result is None:
            rows.append({"item": item["item"], "better": "", "raw": "", "reason": "", "clipped": "", "status": "failed"})
        else:
            better, raw, reason, clipped = result
            rows.append({"item": item["item"], "better": better, "raw": raw, "reason": reason, "clipped": clipped, "status": "ok"})
        write_csv(target, READ_FIELDS, rows)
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
