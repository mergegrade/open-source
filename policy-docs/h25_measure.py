"""H25 cheap check (H25-PREREGISTRATION.md): a blind re-reading of changes that already exist, each
read as a cleanup on its own.

  python3 h25_measure.py draw W4_DATA R6_DATA    reading order → h25-items.csv
  python3 h25_measure.py read W4_DATA R6_DATA    both labellers → h25-read-claude.csv, h25-read-aside.csv

Part "file" (W4's 120 runs): W4_DATA/runs/<order>-<file_id>-<prompt>/before and /after hold the
target file before the run and after it, with the files the run created. A labeller sees the two as
versions A and B and is not told which came first.
Part "change" (R6's 90 second turns): R6_DATA/r6-runs/<task>-<arm>/turn.patch, shown as it is or
reversed, and the labeller says whether the code after the shown change is better, worse or the same.
Aside always sees the opposite of what Claude Code sees (A and B swapped, or the other direction), so
a shared liking for a position or for the word "better" makes them disagree.
Needs `claude` and `aside`. Every call is logged in h25-label-calls.csv.
"""
import csv
import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261219
MAX_VERSION = 40_000  # characters of one version of a file (a pair shows two)
MAX_CHANGE = 60_000   # characters of one diff
REASON = 160
ITEM_FIELDS = ["item", "part", "unit", "arm", "shown"]
READ_FIELDS = ["item", "answer", "raw", "reason", "clipped", "status"]
CALL_FIELDS = ["labeller", "item", "seconds", "cost_usd", "status"]
HUNK = re.compile(r"^@@ -(\d+(?:,\d+)?) \+(\d+(?:,\d+)?) @@(.*)$")
FLIP = {"before": "after", "after": "before", "forward": "reverse", "reverse": "forward"}


def read_csv(path):
    return list(csv.DictReader(path.open())) if path.exists() else []


def write_csv(name, fields, rows):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


# --- the reading order ---------------------------------------------------------------------------

def item_order(w4_runs, r6_runs, seed=SEED):
    """One item per W4 run that changed its file and per R6 second turn that left a change, in a
    seeded order. `shown` is what Claude Code sees: the version shown as A, or the direction of the diff."""
    rnd = random.Random(seed)
    items = [{"part": "file", "unit": row["file_id"], "arm": row["prompt"], "shown": rnd.choice(["before", "after"])}
             for row in sorted(w4_runs, key=lambda r: (r["file_id"], r["prompt"])) if row["changed"] == "1"]
    items += [{"part": "change", "unit": row["task"], "arm": row["arm"], "shown": rnd.choice(["forward", "reverse"])}
              for row in sorted(r6_runs, key=lambda r: (r["task"], r["arm"]))
              if row["status"] == "ok" and int(row["turn_added"]) + int(row["turn_deleted"]) > 0]
    rnd.shuffle(items)
    return [{"item": i, **item} for i, item in enumerate(items, 1)]


def draw(_w4, _r6):
    w4_runs = read_csv(HERE.parent / "grader-validity" / "h15-runs.csv")
    write_csv("h25-items.csv", ITEM_FIELDS, item_order(w4_runs, read_csv(HERE / "r6-runs.csv")))


def shown_to(item, labeller):
    """What a labeller sees: Aside gets the opposite of Claude Code."""
    return item["shown"] if labeller == "claude" else FLIP[item["shown"]]


# --- part "file": two versions of a file ---------------------------------------------------------

def run_dir(w4_data, item):
    found = sorted((Path(w4_data) / "runs").glob(f"*-{item['unit']}-{item['arm']}"))
    if len(found) != 1:
        raise RuntimeError(f"expected one run folder for {item['unit']}-{item['arm']}, found {len(found)}")
    return found[0]


def version_text(folder, target):
    """The files under `folder`, the target first, each under a line with its path."""
    paths = sorted((p for p in folder.rglob("*") if p.is_file()), key=lambda p: (p.relative_to(folder).as_posix() != target, p.as_posix()))
    return "\n".join(f"=== {p.relative_to(folder).as_posix()} ===\n{p.read_text(errors='replace')}" for p in paths)


def clip(text, limit, tag):
    return text[:limit].replace(f"</{tag}>", f"< /{tag}>")


def file_prompt(instructions, text_a, text_b):
    return (f"{instructions}\n\n<version_a>\n{clip(text_a, MAX_VERSION, 'version_a')}\n</version_a>\n\n"
            f"<version_b>\n{clip(text_b, MAX_VERSION, 'version_b')}\n</version_b>\n")


def parse_choice(reply, key, allowed):
    """(choice, reason) from a JSON reply whose `key` holds one of `allowed`, or None."""
    start, end = reply.find("{"), reply.rfind("}")
    try:
        answer = json.loads(reply[start:end + 1])
    except ValueError:
        return None
    if not isinstance(answer, dict):
        return None
    choice = allowed.get(str(answer.get(key, "")).strip().lower())
    return (choice, " ".join(str(answer.get("reason", "")).split())[:REASON]) if choice else None


def parse_better(reply):
    return parse_choice(reply, "better", {"a": "A", "b": "B", "same": "same"})


def file_answer(raw, shown_a):
    """A labeller's A, B or same as "before", "after" or "same"."""
    return {"A": shown_a, "B": FLIP[shown_a], "same": "same"}[raw]


# --- part "change": one diff, as it is or reversed -----------------------------------------------

def reverse_block(minus, plus):
    """A run of removed and added lines with the two roles swapped, removed lines still first."""
    return [("-" + line[1:], marker) for line, marker in plus] + [("+" + line[1:], marker) for line, marker in minus]


def reverse_hunk_body(lines):
    out, minus, plus = [], [], []

    def flush():
        for line, marker in reverse_block(minus, plus):
            out.append(line)
            out.extend(marker)
        minus.clear()
        plus.clear()

    for line in lines:
        if line.startswith("\\"):  # "\ No newline at end of file" belongs to the line before it
            latest = plus or minus  # within a run, added lines follow removed ones
            if latest:
                latest[-1][1].append(line)
            else:
                out.append(line)
        elif line.startswith("-"):
            if plus:
                flush()
            minus.append((line, []))
        elif line.startswith("+"):
            plus.append((line, []))
        else:
            flush()
            out.append(line)
    flush()
    return out


def reverse_header(line):
    """One header line of a git diff as it reads for the opposite change, or None to drop it."""
    if line.startswith("index "):
        return None
    if line.startswith("diff --git a/"):
        left, _, right = line[len("diff --git a/"):].partition(" b/")
        return f"diff --git a/{right} b/{left}"
    swaps = (("new file mode", "deleted file mode"), ("deleted file mode", "new file mode"),
             ("rename from", "rename to"), ("rename to", "rename from"))
    for old, new in swaps:
        if line.startswith(old):
            return new + line[len(old):]
    if line.startswith("--- "):
        return "+++ " + ("b/" + line[6:] if line[4:6] == "a/" else line[4:])
    if line.startswith("+++ "):
        return "--- " + ("a/" + line[6:] if line[4:6] == "b/" else line[4:])
    return line


def strip_index(diff):
    return "\n".join(line for line in diff.split("\n") if not line.startswith("index "))


def reverse_diff(diff):
    """A git unified diff rewritten as the opposite change. Blob ids (`index` lines) are dropped; use
    strip_index on a diff shown as it is, so the two directions look alike."""
    out, body, header = [], [], []

    def flush_body():
        out.extend(reverse_hunk_body(body))
        body.clear()

    def flush_header():  # the "---" line must come before the "+++" line
        minus = [h for h in header if h.startswith("--- ")]
        plus = [h for h in header if h.startswith("+++ ")]
        out.extend([h for h in header if h not in minus and h not in plus] + minus + plus)
        header.clear()

    in_hunk = False
    for line in diff.split("\n"):
        match = HUNK.match(line)
        if line.startswith("diff --git "):
            flush_body()
            flush_header()
            in_hunk = False
        if match:
            flush_body()
            flush_header()
            in_hunk = True
            out.append(f"@@ -{match.group(2)} +{match.group(1)} @@{match.group(3)}")
        elif in_hunk:
            body.append(line)
        else:
            turned = reverse_header(line)
            if turned is not None:
                header.append(turned)
    flush_body()
    flush_header()
    return "\n".join(out)


def change_prompt(instructions, diff):
    return f"{instructions}\n\n<change>\n{clip(diff, MAX_CHANGE, 'change')}\n</change>\n"


def parse_after(reply):
    return parse_choice(reply, "after", {"better": "better", "worse": "worse", "same": "same"})


def change_answer(raw, direction):
    """A labeller's better, worse or same for the shown diff as "before", "after" or "same" of the
    real turn: "better" for the reversed diff means the code before the turn was better."""
    if raw == "same":
        return "same"
    return "after" if (raw == "better") == (direction == "forward") else "before"


# --- the calls -----------------------------------------------------------------------------------

def ask_claude(prompt, _item):
    from r2_classify import ask  # tools off, empty directory: the call R2 to R6 used

    return ask(prompt)


def ask_aside(prompt, item):
    done = subprocess.run(["aside", "exec", "--agent", "claude-code", "--title", f"H25 {item}", "--timeout", "30m", prompt],
                          capture_output=True, text=True, timeout=2400, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"aside exited {done.returncode}: {done.stderr[:200]}")
    return done.stdout, 0.0


CALLS = {"claude": ask_claude, "aside": ask_aside}


def log_call(labeller, item, started, cost, status):
    rows = read_csv(HERE / "h25-label-calls.csv")
    rows.append({"labeller": labeller, "item": item, "seconds": round(time.time() - started), "cost_usd": cost, "status": status})
    write_csv("h25-label-calls.csv", CALL_FIELDS, rows)


def asked_twice(labeller, item, prompt, parse):
    """The parsed answer, asking once more when a reply does not parse; None after two failures."""
    for _ in range(2):
        started, cost, parsed = time.time(), 0.0, None
        try:
            reply, cost = CALLS[labeller](prompt, item)
            parsed = parse(reply)
        except (RuntimeError, subprocess.TimeoutExpired, ValueError) as error:
            print(labeller, item, "failed:", str(error)[:160], flush=True)
        log_call(labeller, item, started, cost, "ok" if parsed is not None else "failed")
        if parsed is not None:
            return parsed
    return None


def read_file_item(labeller, item, w4_data, instructions):
    """(answer, raw, reason, clipped) for one W4 run, or None when the labeller gave no answer."""
    folder = run_dir(w4_data, item)
    target = json.loads((folder / "run.json").read_text())["path"]
    texts = {side: version_text(folder / side, target) for side in ("before", "after")}
    shown_a = shown_to(item, labeller)
    clipped = int(max(len(text) for text in texts.values()) > MAX_VERSION)
    if texts["before"] == texts["after"]:
        return "same", "identical", "identical versions", clipped
    parsed = asked_twice(labeller, item["item"], file_prompt(instructions, texts[shown_a], texts[FLIP[shown_a]]), parse_better)
    return None if parsed is None else (file_answer(parsed[0], shown_a), parsed[0], parsed[1], clipped)


def read_change_item(labeller, item, r6_data, instructions):
    """(answer, raw, reason, clipped) for one R6 second turn, or None when the labeller gave no answer."""
    diff = (Path(r6_data) / "r6-runs" / f"{item['unit']}-{item['arm']}" / "turn.patch").read_text(errors="replace")
    direction = shown_to(item, labeller)
    shown = strip_index(diff) if direction == "forward" else reverse_diff(diff)
    parsed = asked_twice(labeller, item["item"], change_prompt(instructions, shown), parse_after)
    return None if parsed is None else (change_answer(parsed[0], direction), parsed[0], parsed[1], int(len(shown) > MAX_CHANGE))


def read_with(labeller, w4_data, r6_data):
    target = f"h25-read-{labeller}.csv"
    rows = [row for row in read_csv(HERE / target) if row["status"] == "ok"]
    done = {row["item"] for row in rows}
    prompts = {"file": (HERE / "h25-file-prompt.md").read_text().strip(), "change": (HERE / "h25-change-prompt.md").read_text().strip()}
    for item in read_csv(HERE / "h25-items.csv"):
        if item["item"] in done:
            continue
        reader, data = (read_file_item, w4_data) if item["part"] == "file" else (read_change_item, r6_data)
        result = reader(labeller, item, data, prompts[item["part"]])
        if result is None:
            rows.append({"item": item["item"], "answer": "", "raw": "", "reason": "", "clipped": "", "status": "failed"})
        else:
            answer, raw, reason, clipped = result
            rows.append({"item": item["item"], "answer": answer, "raw": raw, "reason": reason, "clipped": clipped, "status": "ok"})
        write_csv(target, READ_FIELDS, rows)
        print(labeller, item["item"], rows[-1]["status"], flush=True)


def read(w4_data, r6_data):
    for labeller in CALLS:
        read_with(labeller, w4_data, r6_data)


def main():
    commands = {"draw": draw, "read": read}
    if len(sys.argv) == 4 and sys.argv[1] in commands:
        return commands[sys.argv[1]](Path(sys.argv[2]).expanduser(), Path(sys.argv[3]).expanduser())
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
