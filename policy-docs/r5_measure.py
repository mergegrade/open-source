"""R5: what is measured on each run's diff. The diffs stay in DATA_DIR and are not committed.

Usage:
  python3 r5_measure.py patterns DATA_DIR   line patterns on added lines → r5-pattern-counts.csv
  python3 r5_measure.py draw DATA_DIR       the blind reading order → r5-judge-items.csv
  python3 r5_measure.py label DATA_DIR      both labellers, one diff per call → r5-judge-claude.csv,
                                            r5-judge-aside.csv (item, rule, evidence, status)

A run's diff is DATA_DIR/runs/<task>-<condition>/diff.patch (PREREGISTRATION-R5.md, "What a run
leaves"). Needs `claude` and `aside` for `label`.
"""
import csv
import json
import random
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from r2_classify import ask
from r2_reaudit import load_rules
from r4b_measure import count_diff, pattern_languages

HERE = Path(__file__).resolve().parent
SEED = 20261216
MAX_DIFF = 40_000
EVIDENCE = 160
CONDITIONS = ("with", "without")
JUDGE_FIELDS = ["item", "rule", "evidence", "status"]


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def write_csv(name, fields, rows):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def diff_path(data_dir, task, condition):
    return Path(data_dir) / "runs" / f"{task}-{condition}" / "diff.patch"


def repo_patterns(repo):
    """The line patterns a repository's confirmed rules map to (r4b-rules.csv → r4b-patterns.csv)."""
    names = {row["pattern"] for row in read_csv("r4b-rules.csv") if row["repo"] == repo and row["pattern"]}
    return [row for row in read_csv("r4b-patterns.csv") if row["pattern"] in names]


def pattern_counts(diff, patterns):
    """(added code lines, {pattern: matches}) for one diff, counted as R4b counts added lines."""
    counts = Counter()
    compiled = [(p["pattern"], pattern_languages(p), re.compile(p["regex"])) for p in patterns]
    count_diff(diff, counts, (), compiled, 0)
    lines = sum(value for key, value in counts.items() if key[0].startswith("lines:"))
    return lines, {p["pattern"]: counts[(f"match:{p['pattern']}",)] for p in patterns}


def patterns(data_dir):
    rows = []
    for task in read_csv("r5-tasks.csv"):
        chosen = repo_patterns(task["repo"])
        for condition in CONDITIONS:
            path = diff_path(data_dir, task["task"], condition)
            if not path.exists():
                continue
            lines, matches = pattern_counts(path.read_text(errors="replace"), chosen)
            rows.append({"task": task["task"], "condition": condition, "pattern": "", "matches": "", "added_code_lines": lines})
            rows += [{"task": task["task"], "condition": condition, "pattern": name, "matches": n, "added_code_lines": lines}
                     for name, n in sorted(matches.items())]
    write_csv("r5-pattern-counts.csv", ["task", "condition", "pattern", "matches", "added_code_lines"], rows)


def reading_order(runs, seed=SEED):
    """Item numbers for the runs that left a diff, in a seeded order that hides task and condition."""
    keys = sorted((row["task"], row["condition"]) for row in runs)
    random.Random(seed).shuffle(keys)
    return [{"item": i, "task": task, "condition": condition} for i, (task, condition) in enumerate(keys, 1)]


def draw(data_dir):
    runs = [row for row in read_csv("r5-runs.csv")
            if row["status"] in ("ok", "timeout") and diff_path(data_dir, row["task"], row["condition"]).exists()]
    write_csv("r5-judge-items.csv", ["item", "task", "condition"], reading_order(runs))


def judge_prompt(instructions, quotes, diff):
    rules = "\n".join(f"{n}. {' '.join(quote.split())}" for n, quote in enumerate(quotes, 1))
    body = diff[:MAX_DIFF].replace("</diff>", "< /diff>")
    return f"{instructions}\n\nRULES\n{rules}\n\n<diff>\n{body}\n</diff>\n"


def parse_violations(reply, rule_count):
    """{rule: evidence} from a reply, or None when it is not the asked JSON."""
    start, end = reply.find("{"), reply.rfind("}")
    try:
        answer = json.loads(reply[start:end + 1])
    except ValueError:
        return None
    found = answer.get("violations") if isinstance(answer, dict) else None
    if not isinstance(found, list):
        return None
    out = {}
    for entry in found:
        if not isinstance(entry, dict) or not str(entry.get("rule", "")).strip().isdigit():
            return None
        number = int(str(entry["rule"]).strip())
        if 1 <= number <= rule_count:
            out.setdefault(number, " ".join(str(entry.get("evidence", "")).split())[:EVIDENCE])
    return out


def ask_aside(prompt, item):
    done = subprocess.run(["aside", "exec", "--agent", "claude-code", "--title", f"R5 diff {item}", "--timeout", "30m", prompt],
                          capture_output=True, text=True, timeout=2400, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"aside exited {done.returncode}: {done.stderr[:200]}")
    return done.stdout, 0.0


def task_quotes():
    rules = load_rules()
    quotes = {}
    for row in sorted(read_csv("r5-task-rules.csv"), key=lambda r: (r["task"], int(r["n"]))):
        quotes.setdefault(row["task"], []).append(rules[int(row["rule"]) - 1]["quote"])
    return quotes


def label_with(name, call, data_dir):
    target = f"r5-judge-{name}.csv"
    rows = [row for row in read_csv(target) if row["status"] == "ok"]
    done = {row["item"] for row in rows}
    instructions = (HERE / "r5-judge-prompt.md").read_text().strip()
    quotes = task_quotes()
    for item in read_csv("r5-judge-items.csv"):
        if item["item"] in done:
            continue
        diff = diff_path(data_dir, item["task"], item["condition"]).read_text(errors="replace")
        prompt = judge_prompt(instructions, quotes[item["task"]], diff)
        parsed = None
        for _ in range(2):  # asked once more when the answer does not parse
            try:
                parsed = parse_violations(call(prompt, item["item"])[0], len(quotes[item["task"]]))
            except (RuntimeError, subprocess.TimeoutExpired, ValueError) as error:
                print(name, item["item"], "failed:", str(error)[:160], flush=True)
            if parsed is not None:
                break
        if parsed is None:
            rows.append({"item": item["item"], "rule": "", "evidence": "", "status": "failed"})
        else:  # a row with an empty rule records an item that was read and broke no rule
            rows.append({"item": item["item"], "rule": "", "evidence": "", "status": "ok"})
            rows += [{"item": item["item"], "rule": rule, "evidence": text, "status": "ok"} for rule, text in sorted(parsed.items())]
        write_csv(target, JUDGE_FIELDS, rows)
        print(name, item["item"], "ok" if parsed is not None else "failed", flush=True)


def label(data_dir):
    label_with("claude", lambda prompt, _: ask(prompt), data_dir)
    label_with("aside", ask_aside, data_dir)


def main():
    commands = {"patterns": patterns, "draw": draw, "label": label}
    if len(sys.argv) == 3 and sys.argv[1] in commands:
        return commands[sys.argv[1]](Path(sys.argv[2]))
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
