"""R4b step 2: added lines and pattern matches in the 90 days before and after each repository's event day.

Usage: python3 r4b_measure.py WORK_DIR. Reads r4b-rules.csv, r4b-dates.csv, r4b-patterns.csv and
r1-repos.csv (head dates); clones each repository since 92 days before its event day into
WORK_DIR/r4b; writes r4b-events.csv (repo, event_day, rules, status) and r4b-counts.csv
(repo, window, who, key, value). Keys: lines:<language>, match:<pattern>, new_files, new_files_over.
"""
import csv
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOW = 90
HISTORY_START = date(2025, 1, 1)
LANGUAGES = {"ts": (".ts", ".tsx", ".mts", ".cts"), "js": (".js", ".jsx", ".mjs", ".cjs"), "py": (".py",)}
SKIPPED_PATH = re.compile(
    r"(^|/)(node_modules|vendor|vendors|third_party|dist|build|out|coverage|__snapshots__|generated|gen|\.yarn|migrations)/"
    r"|\.min\.(js|css)$|\.d\.ts$|\.snap$|_pb2\.py$|\.generated\.|(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml)$")
AGENT_TRAILER = re.compile(
    r"(?im)^(co-authored-by|generated-by|assisted-by|signed-off-by):.*\b(claude|copilot|cursor|codex|devin|gemini|aider|openhands|jules|"
    r"windsurf|cline|opencode|amp)\b|generated with \[?claude code|🤖 generated with")
AGENT_AUTHOR = re.compile(r"(?i)\b(claude|copilot|devin|codex|cursor|jules|openhands|sweep|aider)\b")
DEPENDENCY_BOT = re.compile(r"(?i)dependabot|renovate|greenkeeper|snyk-bot|github-actions\[bot\]")
MARK = "\x01commit\x01"
MAX_LINE = 500


def read_csv(name):
    return list(csv.DictReader((HERE / name).open()))


def language_of(path):
    if SKIPPED_PATH.search(path):
        return None
    return next((name for name, endings in LANGUAGES.items() if path.endswith(endings)), None)


def pattern_languages(pattern):
    return pattern["languages"].split("+")


def events(rules, dates, head_dates):
    """Per repository: the day most mapped rules entered (ties: the earliest) and the rules of that day."""
    dated = {d["rule"]: d for d in dates if d["date"] and not d["note"]}
    by_repo = {}
    for rule in rules:
        if rule["rule"] in dated:
            by_repo.setdefault(rule["repo"], []).append((dated[rule["rule"]]["date"], rule))
    found = {}
    for repo, items in by_repo.items():
        per_day = Counter(day for day, _ in items)
        day = min(per_day, key=lambda d: (-per_day[d], d))
        event = date.fromisoformat(day)
        head = date.fromisoformat(head_dates[repo][:10])
        status = "ok"
        if event - timedelta(days=WINDOW) < HISTORY_START:
            status = "before_window_outside_history"
        elif event + timedelta(days=WINDOW) > head:
            status = "after_window_incomplete"
        found[repo] = {"day": event, "rules": [rule for d, rule in items if d == day], "status": status}
    return found


def who_of(author, message):
    if DEPENDENCY_BOT.search(author):
        return None
    return "agent" if AGENT_TRAILER.search(message) or AGENT_AUTHOR.search(author) else "human"


def window_of(day, event):
    if event - timedelta(days=WINDOW) <= day < event:
        return "before"
    if event < day <= event + timedelta(days=WINDOW):
        return "after"
    return None


def count_log(log_text, event, patterns, boundary, limit):
    """Counts per (window, who) from `git log -p` output with MARK-separated commits."""
    counts = Counter()
    compiled = [(p["pattern"], pattern_languages(p), re.compile(p["regex"])) for p in patterns]
    for block in log_text.split(MARK)[1:]:
        header, _, rest = block.partition("\n")
        commit, when, author = header.split("\x02", 2)
        message, _, diff = rest.partition("\x03")
        window = window_of(date.fromisoformat(when[:10]), event)
        who = who_of(author, message)
        if window is None or who is None or commit in boundary:
            continue
        count_diff(diff, counts, (window, who), compiled, limit)
    return counts


def count_diff(diff, counts, key, compiled, limit):
    language, new_file, added = None, False, 0

    def close_file():
        if new_file and language:
            counts[(*key, "new_files")] += 1
            if limit and added > limit:
                counts[(*key, "new_files_over")] += 1

    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            close_file()
            language, new_file, added = language_of(line.rsplit(" b/", 1)[-1]), False, 0
        elif line.startswith("new file mode"):
            new_file = True
        elif language and line.startswith("+") and not line.startswith("+++"):
            added += 1
            text = line[1:]
            if len(text) > MAX_LINE or not text.strip():
                continue
            counts[(*key, f"lines:{language}")] += 1
            for name, languages, regex in compiled:
                if language in languages and regex.search(text):
                    counts[(*key, f"match:{name}")] += 1
    close_file()


def measure(repo, event, patterns, work_dir):
    clone_dir = work_dir / "r4b" / repo.replace("/", "__")
    since = (event["day"] - timedelta(days=WINDOW + 2)).isoformat()
    if not clone_dir.exists():
        done = subprocess.run(["git", "clone", "-q", f"--shallow-since={since}", "--single-branch", "--no-checkout", "--no-tags",
                               f"https://github.com/{repo}.git", str(clone_dir)], capture_output=True, timeout=2400, check=False)
        if done.returncode != 0:
            subprocess.run(["rm", "-rf", str(clone_dir)], check=False)
            return None
    shallow_file = clone_dir / ".git" / "shallow"
    boundary = set(shallow_file.read_text().split()) if shallow_file.exists() else set()
    until = (event["day"] + timedelta(days=WINDOW + 1)).isoformat()
    log = subprocess.run(["git", "-C", str(clone_dir), "log", "--no-merges", "-p", "--unified=0", "--no-color", "--no-renames",
                          f"--since={since}", f"--until={until}", f"--format={MARK}%H%x02%cI%x02%an <%ae>%n%B%x03"],
                         capture_output=True, timeout=1800, check=False)
    if log.returncode != 0:
        return None
    limits = [int(r["file_length_limit"]) for r in event["rules"] if r["file_length_limit"]]
    return count_log(log.stdout.decode("utf-8", "replace"), event["day"], patterns, boundary, min(limits) if limits else 0)


def process(repo, event, patterns, work_dir):
    if event["status"] != "ok":
        return repo, event["status"], None
    try:
        counts = measure(repo, event, patterns, work_dir)
    except subprocess.TimeoutExpired:
        counts = None
    return repo, "ok" if counts is not None else "clone_failed", counts


def main():
    work_dir = Path(sys.argv[1])
    (work_dir / "r4b").mkdir(parents=True, exist_ok=True)
    rules = [r for r in read_csv("r4b-rules.csv") if r["pattern"] or r["file_length_limit"]]
    head_dates = {r["repo"]: r["head_date"] for r in read_csv("r1-repos.csv")}
    found = events(rules, read_csv("r4b-dates.csv"), head_dates)
    patterns = read_csv("r4b-patterns.csv")
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda item: process(item[0], item[1], patterns, work_dir), sorted(found.items())))
    with (HERE / "r4b-events.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["repo", "event_day", "rules", "status"])
        for repo, status, _ in results:
            writer.writerow([repo, found[repo]["day"].isoformat(), " ".join(r["rule"] for r in found[repo]["rules"]), status])
    with (HERE / "r4b-counts.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["repo", "window", "who", "key", "value"])
        for repo, _, counts in results:
            writer.writerows([repo, *key, value] for key, value in sorted((counts or {}).items()))
    print(Counter(status for _, status, _ in results))


if __name__ == "__main__":
    main()
