"""R5: task candidates, mined from each pool repository's recent commits.

Usage:
  python3 r5_tasks.py pool
      writes r5-pool.csv: repositories with 8 or more confirmed maintainability rules in agent
      files, most rules first (order, repo, language, stars, agent_rules).
  python3 r5_tasks.py mine CLONES_DIR
      reads CLONES_DIR/<owner>__<name> (cloned with history since 125 days before today), writes
      r5-task-candidates.csv: per repository at most 15 eligible commits, newest first, and
      r5-mining-log.csv (head commit, commits read and why they were left out).
  python3 r5_tasks.py schedule
      reads r5-tasks.csv (the tasks that passed the check), writes r5-schedule.csv: the run order.

Commits are read along the first-parent line of the default branch; a merge commit counts as one
change against its first parent. A candidate is a small real change that came with tests (PREREGISTRATION-R5.md, "Tasks"). The
commit message is not written here: the run script reads it from the clone.
"""
import csv
import random
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import r2_reaudit
from r1_detect import classify
from r4b_measure import DEPENDENCY_BOT, SKIPPED_PATH
from r5_docs import SEED, clone_of, repo_quotes, versions

HERE = Path(__file__).resolve().parent
MIN_AGENT_RULES = 8
WINDOW_DAYS = 120
PER_REPO = 15
CODE = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs", ".py")
SOURCE_FILES = (1, 5)
SOURCE_ADDED = (20, 200)
SOURCE_DELETED_MAX = 200
TEST_ADDED_MIN = 10
FILES_MAX = 12
MIN_RULES_AT_BASE = 3
MIN_MESSAGE = 20
TEST_NAME = re.compile(r"(\.(test|spec)\.[cm]?[jt]sx?$)|((^|/)test_[^/]*\.py$)|(_test\.py$)|((^|/)conftest\.py$)")
TEST_DIR = re.compile(r"(^|/)(__tests__|tests?|specs?)/")
SUPPORT = re.compile(r"(^|/)(__snapshots__|__fixtures__|fixtures|testdata|test-data|__mocks__|mocks)/|\.snap$")
HEAVY_TEST = re.compile(r"(^|/)(e2e|cypress|playwright|integration|integration[-_]tests?|browser[-_]tests?)/|\.(e2e|integration|browser)\.")
BLOCKED = re.compile(
    r"(^|/)(package\.json|package-lock\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lockb?|pnpm-workspace\.yaml|pyproject\.toml|"
    r"requirements[^/]*\.txt|setup\.py|setup\.cfg|uv\.lock|poetry\.lock|Pipfile(\.lock)?|Cargo\.(toml|lock)|go\.(mod|sum)|"
    r"Dockerfile[^/]*|docker-compose[^/]*)$|(^|/)(\.github|migrations|alembic)/")
PROSE = re.compile(r"\.(md|mdx|rst|txt)$|(^|/)(docs?|\.changeset|changelog\.d|changes|newsfragments)/|(^|/)CHANGELOG", re.I)
SKIPPED_SUBJECT = re.compile(r"(?i)^(revert\b|merge\b|release\b|bump\b|chore\(release\)|chore\(deps|build\(deps|v?\d+\.\d+)")
TRAILER = re.compile(r"(?im)^(co-authored-by|signed-off-by|change-id|reviewed-by|generated-by|assisted-by|claude-session):.*$|^.*generated with \[?claude code.*$")
MERGE_LINE = re.compile(r"(?im)^merge pull request #\d+ from \S+\s*$")
MARK, FIELD, END = "\x01", "\x02", "\x03"


def side_of(path):
    """Which side of a task a changed path is on: source, test, support, prose, heavy, blocked or other."""
    if classify(path) or BLOCKED.search(path):
        return "blocked"
    if HEAVY_TEST.search(path):
        return "heavy"
    if SUPPORT.search(path):
        return "support"
    is_code = path.endswith(CODE) and not path.endswith(".d.ts")
    if is_code and (TEST_NAME.search(path) or TEST_DIR.search(path)):
        return "test"
    if TEST_DIR.search(path):
        return "support"
    if is_code:
        return "blocked" if SKIPPED_PATH.search(path) else "source"
    return "prose" if PROSE.search(path) else "other"


def message_of(body):
    """The commit message a task shows: trailers and tool footers dropped, at most 1,500 characters."""
    text = MERGE_LINE.sub("", TRAILER.sub("", body)).strip()
    return re.sub(r"\n{3,}", "\n\n", text)[:1500]


def why_not(commit):
    """The reason a parsed commit is not a candidate, or None. `commit` has parents, author, body, files."""
    if not 1 <= len(commit["parents"]) <= 2:
        return "root or octopus commit"
    if DEPENDENCY_BOT.search(commit["author"]) or "[bot]" in commit["author"]:
        return "bot author"
    message = message_of(commit["body"])
    if len(message) < MIN_MESSAGE or SKIPPED_SUBJECT.search(message):
        return "message"
    files = commit["files"]
    if not files or len(files) > FILES_MAX:
        return "file count"
    sides = Counter(f["side"] for f in files)
    for side in ("blocked", "heavy", "other"):
        if sides[side]:
            return side
    source = [f for f in files if f["side"] == "source"]
    tests = [f for f in files if f["side"] == "test"]
    if not SOURCE_FILES[0] <= len(source) <= SOURCE_FILES[1]:
        return "source file count"
    if any(f["status"] not in ("A", "M") for f in source + tests + [f for f in files if f["side"] == "support"]):
        return "deleted or renamed file"
    added = sum(f["added"] for f in source)
    if not SOURCE_ADDED[0] <= added <= SOURCE_ADDED[1] or sum(f["deleted"] for f in source) > SOURCE_DELETED_MAX:
        return "source size"
    if not tests or sum(f["added"] for f in tests) < TEST_ADDED_MIN:
        return "tests"
    return None


def parse_log(text):
    """Commits of `git log --raw --numstat` in the format below, oldest fields first."""
    commits = []
    for chunk in text.split(MARK)[1:]:
        head, _, rest = chunk.partition(END)
        sha, parents, name, email, when, body = head.split(FIELD)
        status, files = {}, []
        for line in rest.splitlines():
            if line.startswith(":"):
                meta, _, path = line.partition("\t")
                status[path] = meta.split()[-1][0]
            elif "\t" in line:
                added, deleted, path = line.split("\t", 2)
                files.append({"path": path, "side": side_of(path), "status": status.get(path, "?"),
                              "added": int(added) if added.isdigit() else 0, "deleted": int(deleted) if deleted.isdigit() else 0})
        commits.append({"sha": sha, "parents": parents.split(), "author": f"{name} <{email}>", "when": when, "body": body, "files": files})
    return commits


def git(clone, *args):
    return subprocess.run(["git", "-C", str(clone), "-c", "core.quotePath=false", *args], capture_output=True, check=True).stdout.decode("utf-8", "replace")


def recent_commits(clone):
    head_day = datetime.fromisoformat(git(clone, "log", "-1", "--format=%cI").strip())
    since = (head_day - timedelta(days=WINDOW_DAYS)).date().isoformat()
    shallow = Path(clone, ".git", "shallow")
    boundary = set(shallow.read_text().split()) if shallow.exists() else set()
    log = git(clone, "log", "--first-parent", "--diff-merges=first-parent", "--no-renames", f"--since-as-filter={since}", "--raw", "--numstat",
              f"--format={MARK}%H{FIELD}%P{FIELD}%an{FIELD}%ae{FIELD}%cI{FIELD}%B{END}")
    return [c for c in parse_log(log) if c["sha"] not in boundary]


def pool():
    docs = {row["doc_id"]: row for row in csv.DictReader((HERE / "r2-docs.csv").open())}
    repos = {row["repo"]: row for row in csv.DictReader((HERE / "r1-repos.csv").open())}
    counts = Counter()
    for rule in r2_reaudit.confirmed_rules(r2_reaudit.load_rules(), r2_reaudit.aside_categories()):
        doc = docs[rule["doc_id"]]
        if doc["kind"] == "agent":
            counts[doc["repo"]] += 1
    ranked = sorted(((repo, n) for repo, n in counts.items() if n >= MIN_AGENT_RULES), key=lambda item: (-item[1], item[0].lower()))
    return [{"order": i, "repo": repo, "language": repos[repo]["language"], "stars": repos[repo]["stars"], "agent_rules": n}
            for i, (repo, n) in enumerate(ranked, 1)]


def write(name, rows, fields):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def candidates_of(clone, repo):
    quotes = repo_quotes(repo)
    reasons, rows = Counter(), []
    for commit in recent_commits(clone):
        reason = why_not(commit)
        if reason is None and len(rows) < PER_REPO:
            base = commit["parents"][0]
            _, stats = versions(clone, base, quotes)
            if len(stats["agent_rules"]) < MIN_RULES_AT_BASE:
                reason = "fewer than 3 rules at the base"
            else:
                files = commit["files"]
                rows.append({"repo": repo, "commit": commit["sha"], "base": base, "day": commit["when"][:10],
                             "source_files": sum(f["side"] == "source" for f in files),
                             "source_added": sum(f["added"] for f in files if f["side"] == "source"),
                             "test_files": sum(f["side"] == "test" for f in files),
                             "test_added": sum(f["added"] for f in files if f["side"] == "test"),
                             "support_files": sum(f["side"] == "support" for f in files),
                             "agent_rules_at_base": len(stats["agent_rules"]), "rules_at_base": len(stats["all_rules"]),
                             "removed_lines": sum(d["removed_lines"] for d in stats["documents"])})
        reasons[reason or ("kept" if len(rows) <= PER_REPO else "over the cap")] += 1
    return rows, reasons


def mine(clones):
    out, log = [], []
    for entry in pool():
        clone = clone_of(clones, entry["repo"])
        if not (clone / ".git").exists() and not (clone / "HEAD").exists():
            log.append({"repo": entry["repo"], "head": "", "commits": 0, "candidates": 0, "reasons": "no clone"})
            continue
        rows, reasons = candidates_of(clone, entry["repo"])
        for rank, row in enumerate(rows, 1):
            out.append({"candidate": f"{entry['order']:02d}-{rank:02d}", **row})
        log.append({"repo": entry["repo"], "head": git(clone, "rev-parse", "HEAD").strip(), "commits": sum(reasons.values()),
                    "candidates": len(rows), "reasons": "; ".join(f"{k} {v}" for k, v in reasons.most_common())})
        print(entry["repo"], len(rows), dict(reasons))
    write("r5-task-candidates.csv", out, ["candidate", "repo", "commit", "base", "day", "source_files", "source_added", "test_files",
                                           "test_added", "support_files", "agent_rules_at_base", "rules_at_base", "removed_lines"])
    write("r5-mining-log.csv", log, ["repo", "head", "commits", "candidates", "reasons"])


def run_order(tasks, seed=SEED):
    """Every task under both conditions, in one seeded order."""
    runs = [(task, condition) for task in sorted(tasks) for condition in ("with", "without")]
    random.Random(seed).shuffle(runs)
    return [{"seq": i, "task": task, "condition": condition} for i, (task, condition) in enumerate(runs, 1)]


def schedule():
    tasks = [row["task"] for row in csv.DictReader((HERE / "r5-tasks.csv").open())]
    write("r5-schedule.csv", run_order(tasks), ["seq", "task", "condition"])


def main():
    if sys.argv[1:] == ["schedule"]:
        return schedule()
    if sys.argv[1:] == ["pool"]:
        return write("r5-pool.csv", pool(), ["order", "repo", "language", "stars", "agent_rules"])
    if len(sys.argv) == 3 and sys.argv[1] == "mine":
        return mine(sys.argv[2])
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
