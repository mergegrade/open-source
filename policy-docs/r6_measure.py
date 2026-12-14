"""R6 (rules against feedback, PREREGISTRATION-R6.md): the run order, the blind reading orders and
the two readings (pairs of versions, and rule violations of the new diffs).

  python3 r6_measure.py schedule            the order of the 90 second-turn runs → r6-schedule.csv
  python3 r6_measure.py draw DATA_DIR       reading orders → r6-pair-items.csv, r6-judge-items.csv
  python3 r6_measure.py pairs DATA_DIR      both labellers on every pair → r6-pair-claude.csv, r6-pair-aside.csv
  python3 r6_measure.py rules DATA_DIR      both labellers on the 90 new diffs against the task's rules
                                            (R5's prompt and rule lists) → r6-judge-claude.csv, r6-judge-aside.csv

DATA_DIR is R5's data folder. A version's diff is the whole change against the task's start state:
  N  DATA_DIR/runs/<task>-without/diff.patch        R  DATA_DIR/runs/<task>-with/diff.patch
  F, S, RF  DATA_DIR/r6-runs/<task>-<arm>/diff.patch
The task text shown with a pair is DATA_DIR/runs/<task>-with/prompt.txt. Needs `claude` and `aside`
for `pairs` and `rules`. Every call is logged in r6-label-calls.csv (labeller, kind, item, seconds,
cost_usd, status).
"""
import csv
import json
import random
import subprocess
import sys
import time
from pathlib import Path

from r5_measure import ask_aside, judge_prompt, parse_violations, task_quotes

HERE = Path(__file__).resolve().parent
SEED = 20261218
MAX_DIFF = 30_000  # per version; a pair shows two
REASON = 160
NEW_ARMS = ("F", "S", "RF")
FIRST_RUN = {"N": "without", "R": "with"}
# The arm named first is the one the comparison asks about; the verdict is "first better", "second better" …
COMPARISONS = {"FR": ("F", "R"), "FS": ("F", "S"), "RFR": ("RF", "R"), "RN": ("R", "N")}
FINISHED = ("ok", "timeout", "no_target", "no_prompt")
PAIR_FIELDS = ["item", "better", "raw", "reason", "status"]
JUDGE_FIELDS = ["item", "rule", "evidence", "status"]
CALL_FIELDS = ["labeller", "kind", "item", "seconds", "cost_usd", "status"]


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def write_csv(name, fields, rows):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def schedule_rows(repo_of, seed=SEED):
    """Every task under the three new arms. Repositories come one after another and a task's three
    runs stay together, so the Mac holds one install at a time; the order of repositories, of tasks
    within one and of arms within a task is seeded. repo_of is {task: repository}."""
    rnd = random.Random(seed)
    repos = sorted(set(repo_of.values()))
    rnd.shuffle(repos)
    runs = []
    for repo in repos:
        tasks = sorted(task for task, own in repo_of.items() if own == repo)
        rnd.shuffle(tasks)
        for task in tasks:
            arms = list(NEW_ARMS)
            rnd.shuffle(arms)
            runs += [(task, arm) for arm in arms]
    return [{"seq": i, "task": task, "arm": arm} for i, (task, arm) in enumerate(runs, 1)]


def schedule():
    write_csv("r6-schedule.csv", ["seq", "task", "arm"], schedule_rows({row["task"]: row["repo"] for row in read_csv("r5-tasks.csv")}))


def diff_path(data_dir, task, arm):
    if arm in FIRST_RUN:
        return Path(data_dir) / "runs" / f"{task}-{FIRST_RUN[arm]}" / "diff.patch"
    return Path(data_dir) / "r6-runs" / f"{task}-{arm}" / "diff.patch"


def finished_arms(data_dir):
    """{(task, arm)} whose run finished and left a diff file."""
    done = {(row["task"], "N" if row["condition"] == "without" else "R") for row in read_csv("r5-runs.csv")
            if row["status"] in ("ok", "timeout")}
    done |= {(row["task"], row["arm"]) for row in read_csv("r6-runs.csv") if row["status"] in FINISHED}
    return {key for key in done if diff_path(data_dir, *key).exists()}


def pair_order(tasks, available, seed=SEED):
    """Pairs whose two versions exist, in a seeded order. `first` is what Claude Code sees as A; Aside
    sees the two the other way round, so a shared liking for a position makes them disagree."""
    rnd = random.Random(seed)
    pairs = []
    for task in sorted(tasks):
        for name, (x, y) in COMPARISONS.items():
            first, second = (x, y) if rnd.random() < 0.5 else (y, x)  # drawn for every pair, kept or not
            if (task, x) in available and (task, y) in available:
                pairs.append({"task": task, "comparison": name, "first": first, "second": second})
    rnd.shuffle(pairs)
    return [{"item": i, **pair} for i, pair in enumerate(pairs, 1)]


def judge_order(available, seed=SEED):
    keys = sorted(key for key in available if key[1] in NEW_ARMS)
    random.Random(seed + 1).shuffle(keys)
    return [{"item": i, "task": task, "arm": arm} for i, (task, arm) in enumerate(keys, 1)]


def draw(data_dir):
    available = finished_arms(data_dir)
    tasks = [row["task"] for row in read_csv("r5-tasks.csv")]
    write_csv("r6-pair-items.csv", ["item", "task", "comparison", "first", "second"], pair_order(tasks, available))
    write_csv("r6-judge-items.csv", ["item", "task", "arm"], judge_order(available))


def clip(diff, tag):
    return diff[:MAX_DIFF].replace(f"</{tag}>", f"< /{tag}>")


def pair_prompt(instructions, task_text, diff_a, diff_b):
    return (f"{instructions}\n\n<task>\n{clip(task_text, 'task')}\n</task>\n\n<version_a>\n{clip(diff_a, 'version_a')}\n</version_a>\n\n"
            f"<version_b>\n{clip(diff_b, 'version_b')}\n</version_b>\n")


def parse_better(reply):
    """("A"|"B"|"same", reason) from a reply, or None when it is not the asked JSON."""
    start, end = reply.find("{"), reply.rfind("}")
    try:
        answer = json.loads(reply[start:end + 1])
    except ValueError:
        return None
    choice = str(answer.get("better", "")).strip() if isinstance(answer, dict) else ""
    choice = {"a": "A", "b": "B", "same": "same"}.get(choice.lower())
    return (choice, " ".join(str(answer.get("reason", "")).split())[:REASON]) if choice else None


def sides(item, labeller):
    """(arm shown as A, arm shown as B) for a labeller: Aside reads the reverse of Claude Code."""
    return (item["first"], item["second"]) if labeller == "claude" else (item["second"], item["first"])


def ask_claude(prompt, _item):
    from r2_classify import ask  # tools off, empty directory: the call R2 to R5 used

    return ask(prompt)


CALLS = {"claude": ask_claude, "aside": ask_aside}


def log_call(labeller, kind, item, started, cost, status):
    rows = read_csv("r6-label-calls.csv")
    rows.append({"labeller": labeller, "kind": kind, "item": item, "seconds": round(time.time() - started),
                 "cost_usd": cost, "status": status})
    write_csv("r6-label-calls.csv", CALL_FIELDS, rows)


def asked_twice(labeller, kind, item, prompt, parse):
    """The parsed answer, asking once more when a reply does not parse; None after two failures."""
    for _ in range(2):
        started, cost, parsed = time.time(), 0.0, None
        try:
            reply, cost = CALLS[labeller](prompt, item)
            parsed = parse(reply)
        except (RuntimeError, subprocess.TimeoutExpired, ValueError) as error:
            print(labeller, kind, item, "failed:", str(error)[:160], flush=True)
        log_call(labeller, kind, item, started, cost, "ok" if parsed is not None else "failed")
        if parsed is not None:
            return parsed
    return None


def pairs_with(labeller, data_dir):
    target = f"r6-pair-{labeller}.csv"
    rows = [row for row in read_csv(target) if row["status"] == "ok"]
    done = {row["item"] for row in rows}
    instructions = (HERE / "r6-pair-prompt.md").read_text().strip()
    for item in read_csv("r6-pair-items.csv"):
        if item["item"] in done:
            continue
        arm_a, arm_b = sides(item, labeller)
        diff_a, diff_b = (diff_path(data_dir, item["task"], arm).read_text(errors="replace") for arm in (arm_a, arm_b))
        if diff_a == diff_b:  # nothing to compare: recorded without a call
            parsed = ("same", "identical diffs")
        else:
            task_text = (Path(data_dir) / "runs" / f"{item['task']}-with" / "prompt.txt").read_text(errors="replace")
            parsed = asked_twice(labeller, "pair", item["item"], pair_prompt(instructions, task_text, diff_a, diff_b), parse_better)
        if parsed is None:
            rows.append({"item": item["item"], "better": "", "raw": "", "reason": "", "status": "failed"})
        else:
            raw, reason = parsed
            rows.append({"item": item["item"], "better": {"A": arm_a, "B": arm_b, "same": "same"}[raw],
                         "raw": "identical" if diff_a == diff_b else raw, "reason": reason, "status": "ok"})
        write_csv(target, PAIR_FIELDS, rows)
        print(labeller, "pair", item["item"], rows[-1]["status"], flush=True)


def rules_with(labeller, data_dir):
    target = f"r6-judge-{labeller}.csv"
    rows = [row for row in read_csv(target) if row["status"] == "ok"]
    done = {row["item"] for row in rows}
    instructions = (HERE / "r5-judge-prompt.md").read_text().strip()
    quotes = task_quotes()
    for item in read_csv("r6-judge-items.csv"):
        if item["item"] in done:
            continue
        diff = diff_path(data_dir, item["task"], item["arm"]).read_text(errors="replace")
        count = len(quotes[item["task"]])
        parsed = asked_twice(labeller, "rules", item["item"], judge_prompt(instructions, quotes[item["task"]], diff),
                             lambda reply: parse_violations(reply, count))
        if parsed is None:
            rows.append({"item": item["item"], "rule": "", "evidence": "", "status": "failed"})
        else:  # as in R5: a row with an empty rule records an item that was read
            rows.append({"item": item["item"], "rule": "", "evidence": "", "status": "ok"})
            rows += [{"item": item["item"], "rule": rule, "evidence": text, "status": "ok"} for rule, text in sorted(parsed.items())]
        write_csv(target, JUDGE_FIELDS, rows)
        print(labeller, "rules", item["item"], "ok" if parsed is not None else "failed", flush=True)


def pairs(data_dir):
    for labeller in CALLS:
        pairs_with(labeller, data_dir)


def rules(data_dir):
    for labeller in CALLS:
        rules_with(labeller, data_dir)


def main():
    if sys.argv[1:] == ["schedule"]:
        return schedule()
    commands = {"draw": draw, "pairs": pairs, "rules": rules}
    if len(sys.argv) == 3 and sys.argv[1] in commands:
        return commands[sys.argv[1]](Path(sys.argv[2]).expanduser())
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
