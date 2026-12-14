"""R2 Amendment 1: Aside labels every quoted rule; only rules both labellers call maintainability count.

  python3 r2_reaudit.py draw              r2-rules.jsonl → r2-reaudit-items.csv (seed 20261215, batches of 100)
  python3 r2_reaudit.py run DATA_DIR      one Aside call per batch; answers in DATA_DIR/r2-reaudit-answer-NN.md (resumable)
  python3 r2_reaudit.py collect DATA_DIR  → r2-reaudit-result.csv (item, rule, category), parsed without edits

The category definitions and the answer parser are the ones the 40-item check used (r2_audit.py).
"""
import csv
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

from r2_audit import DEFINITIONS, parse_answer

HERE = Path(__file__).resolve().parent
SEED = 20261215
BATCH = 100
ITEMS_FILE = "r2-reaudit-items.csv"
RESULT_FILE = "r2-reaudit-result.csv"


def load_rules():
    return [json.loads(line) for line in (HERE / "r2-rules.jsonl").open()]


def plan(rule_count, seed=SEED, batch=BATCH):
    """Every rule once, in a shuffled order, as rows (item, batch, number in batch, rule line)."""
    order = list(range(1, rule_count + 1))
    random.Random(seed).shuffle(order)
    return [(item, (item - 1) // batch + 1, (item - 1) % batch + 1, rule) for item, rule in enumerate(order, 1)]


def draw():
    rules = load_rules()
    with (HERE / ITEMS_FILE).open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["item", "batch", "number", "rule", "doc_id"])
        writer.writerows([*row, rules[row[3] - 1]["doc_id"]] for row in plan(len(rules)))
    print(len(rules), "rules in", (len(rules) - 1) // BATCH + 1, "batches")


def batches():
    grouped = {}
    for row in csv.DictReader((HERE / ITEMS_FILE).open()):
        grouped.setdefault(int(row["batch"]), []).append(row)
    return grouped


def batch_prompt(rows, rules):
    lines = [DEFINITIONS, ""]
    lines += [f"{row['number']}. {' '.join(rules[int(row['rule']) - 1]['quote'].split())}" for row in rows]
    return "\n".join(lines) + "\n"


def ask(prompt, batch):
    done = subprocess.run(["aside", "exec", "--agent", "claude-code", "--title", f"R2 rule categories {batch}", "--timeout", "30m", prompt],
                          capture_output=True, text=True, timeout=2400, check=False)
    if done.returncode != 0:
        raise SystemExit(f"aside exited {done.returncode} on batch {batch}: {done.stderr[:300]}")
    return done.stdout


def run(data_dir):
    rules = load_rules()
    for batch, rows in sorted(batches().items()):
        path = data_dir / f"r2-reaudit-answer-{batch:02d}.md"
        if path.exists():
            continue
        prompt = batch_prompt(rows, rules)
        answer = ask(prompt, batch)
        if len(parse_answer(answer, len(rows))) < len(rows):
            # Asked once more; the second answer is used whole (Amendment 1).
            (data_dir / f"r2-reaudit-answer-{batch:02d}-first.md").write_text(answer)
            answer = ask(prompt, batch)
        path.write_text(answer)
        print(f"batch {batch}: {len(parse_answer(answer, len(rows)))} of {len(rows)} parsed", flush=True)


def collect(data_dir):
    counts = Counter()
    with (HERE / RESULT_FILE).open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["item", "rule", "category"])
        for batch, rows in sorted(batches().items()):
            found = parse_answer((data_dir / f"r2-reaudit-answer-{batch:02d}.md").read_text(), len(rows))
            for row in rows:
                category = found.get(int(row["number"]), "unparsed")
                counts[category] += 1
                writer.writerow([row["item"], row["rule"], category])
    print(dict(counts))


def aside_categories():
    """Rule line → Aside's category, or None when the re-audit has not been collected."""
    path = HERE / RESULT_FILE
    if not path.exists():
        return None
    return {int(row["rule"]): row["category"].strip().lower() for row in csv.DictReader(path.open())}


def confirmed_rules(rules, categories):
    """The labeller's rules that Aside also calls maintainability."""
    return [rule for line, rule in enumerate(rules, 1) if categories.get(line) == "maintainability"]


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "draw":
        draw()
    elif command in ("run", "collect") and len(sys.argv) > 2:
        (run if command == "run" else collect)(Path(sys.argv[2]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
