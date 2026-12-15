"""S1 (PREREGISTRATION-S1.md): task candidates, the chosen tasks and the run order.

  python3 s1_tasks.py mine CLONES_DIR   → s1-task-candidates.csv   (cloud, before any run)
  python3 s1_tasks.py pick              s1-task-checks.csv → s1-tasks.csv
  python3 s1_tasks.py schedule          s1-tasks.csv → s1-schedule.csv
  python3 s1_tasks.py named CLONE BASE PATH...   JSON {path: [test files of BASE named after it]} (for the run script)

A candidate is a commit R5 would take as a task (r5_tasks.why_not) that also adds 60 to 200 source
lines, changes an existing source file of 200 lines or more, has a test file that exists at the
base (so a cleanup has tests to keep passing) and has three or more other source files next to
its main file. Paths, commit ids and counts only: no source text and no commit message is written.
"""
import csv
import json
import random
import re
import sys
from datetime import date, timedelta
from pathlib import Path

from r5_docs import clone_of
from r5_tasks import git, parse_log, side_of, why_not, MARK, FIELD, END

HERE = Path(__file__).resolve().parent
SEED = 20261222
REPOS = ("coleam00/Archon", "firebase/firebase-tools", "actualbudget/actual", "chthollyphile/folia-major")  # the last is the reserve
LAST_DAY = date(2026, 12, 13)
WINDOW_DAYS = 120
ADDED = (60, 200)
BIG_FILE = 200        # lines at the base of the largest file the commit changes
MAX_TARGETS = 3
NEIGHBOUR_LINES = 50
NEIGHBOUR_POOL = 8    # the largest neighbours; the run scores them and cleans the 3 lowest
MIN_NEIGHBOURS = 3
PER_REPO = 10
PER_FILE = 2          # tasks that may share a main file
TOTAL = 30
ARMS = ("N", "C", "E")
TEST_SUBDIRS = ("__tests__", "test", "tests")
STEM = re.compile(r"\.(test|spec)$")
CANDIDATE_FIELDS = ["candidate", "repo", "commit", "base", "day", "source_added", "targets", "target_lines", "guard_tests", "neighbours", "test_paths"]
TASK_FIELDS = ["task", *CANDIDATE_FIELDS]


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def write_csv(name, fields, rows):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


# --- what a commit offers ------------------------------------------------------------------------

def targets_of(files):
    """The existing source files the commit modifies, most added lines first, at most 3."""
    changed = [f for f in files if f["side"] == "source" and f["status"] == "M"]
    return [f["path"] for f in sorted(changed, key=lambda f: (-f["added"], f["path"]))][:MAX_TARGETS]


def stem(path):
    """A file's name without its extensions and without a .test or .spec part."""
    name = path.rsplit("/", 1)[-1]
    name = name[: name.rindex(".")] if "." in name else name
    return STEM.sub("", name)


def tests_named_after(path, tree):
    """Test files of the base tree named after `path`: in its directory or a test folder under it."""
    folder = path.rsplit("/", 1)[0] if "/" in path else ""
    places = {folder, *(f"{folder}/{sub}".lstrip("/") for sub in TEST_SUBDIRS)}
    return [other for other in tree if other != path and side_of(other) == "test" and stem(other) == stem(path)
            and (other.rsplit("/", 1)[0] if "/" in other else "") in places]


def guard_tests(files, targets, tree):
    """Tests a cleanup of the targets must keep passing: the commit's test files that exist at the
    base, and base test files named after a target."""
    modified = [f["path"] for f in files if f["side"] == "test" and f["status"] == "M"]
    named = [test for target in targets for test in tests_named_after(target, tree)]
    return sorted(set(modified + named))


def neighbours_of(main, touched, sizes):
    """Source files next to the main target that the commit does not touch, 50 lines or more, the
    largest first, at most 8. `sizes` maps the directory's files to their line counts at the base."""
    folder = main.rsplit("/", 1)[0] if "/" in main else ""
    near = [(path, lines) for path, lines in sizes.items()
            if (path.rsplit("/", 1)[0] if "/" in path else "") == folder and path not in touched
            and side_of(path) == "source" and lines >= NEIGHBOUR_LINES]
    return [path for path, _ in sorted(near, key=lambda item: (-item[1], item[0]))][:NEIGHBOUR_POOL]


def offer(commit, tree, sizes):
    """A candidate row's fields for an eligible commit, or the reason it is not a candidate."""
    files = commit["files"]
    added = sum(f["added"] for f in files if f["side"] == "source")
    if not ADDED[0] <= added <= ADDED[1]:
        return "source lines outside 60 to 200"
    targets = targets_of(files)
    if not targets or max(sizes.get(path, 0) for path in targets) < BIG_FILE:
        return "no existing file of 200 lines"
    guards = guard_tests(files, targets, tree)
    if not guards:
        return "no test at the base"
    near = neighbours_of(targets[0], {f["path"] for f in files}, sizes)
    if len(near) < MIN_NEIGHBOURS:
        return "fewer than 3 neighbours"
    tests = sorted(f["path"] for f in files if f["side"] == "test" and f["status"] != "D")
    return {"source_added": added, "targets": " ".join(targets), "target_lines": " ".join(str(sizes[path]) for path in targets),
            "guard_tests": " ".join(guards), "neighbours": " ".join(near), "test_paths": " ".join(tests)}


# --- mining --------------------------------------------------------------------------------------

def commits_in_window(clone):
    since = (LAST_DAY - timedelta(days=WINDOW_DAYS)).isoformat()
    log = git(clone, "log", "--first-parent", "--diff-merges=first-parent", "--no-renames", f"--since-as-filter={since}",
              f"--until={LAST_DAY.isoformat()}T23:59:59Z", "--raw", "--numstat", f"--format={MARK}%H{FIELD}%P{FIELD}%an{FIELD}%ae{FIELD}%cI{FIELD}%B{END}")
    shallow = Path(clone, ".git", "shallow")
    boundary = set(shallow.read_text().split()) if shallow.exists() else set()
    return [commit for commit in parse_log(log) if commit["sha"] not in boundary]


def base_view(clone, base, commit):
    """(paths of the base tree, line counts at the base of the commit's files and their folders' files)."""
    tree = git(clone, "ls-tree", "-r", "--name-only", base).splitlines()
    folders = {f["path"].rsplit("/", 1)[0] if "/" in f["path"] else "" for f in commit["files"] if f["side"] == "source"}
    wanted = [path for path in tree if (path.rsplit("/", 1)[0] if "/" in path else "") in folders and side_of(path) == "source"]
    return tree, {path: git(clone, "show", f"{base}:{path}").count("\n") for path in wanted}


def candidates_of(clone, repo):
    rows, reasons = [], {}
    for commit in commits_in_window(clone):
        reason = why_not(commit)
        if reason is None:
            base = commit["parents"][0]
            found = offer(commit, *base_view(clone, base, commit))
            if isinstance(found, dict):
                rows.append({"repo": repo, "commit": commit["sha"], "base": base, "day": commit["when"][:10], **found})
                continue
            reason = found
        reasons[reason] = reasons.get(reason, 0) + 1
    return rows, reasons


def mine(clones):
    out = []
    for number, repo in enumerate(REPOS, 1):
        rows, reasons = candidates_of(clone_of(clones, repo), repo)
        random.Random(f"{SEED}:{repo}").shuffle(rows)
        out += [{"candidate": f"S{number}-{rank:03d}", **row} for rank, row in enumerate(rows, 1)]
        print(repo, len(rows), dict(sorted(reasons.items(), key=lambda item: -item[1])))
    write_csv("s1-task-candidates.csv", CANDIDATE_FIELDS, out)


# --- the chosen tasks and their order ------------------------------------------------------------

def pick_tasks(candidates, checks, repos):
    """Up to 10 checked-and-passed candidates of each repository in candidate order, no more than 2
    sharing a main file. Repositories are taken in `repos` order until there are 30 tasks, so the
    reserve repository only fills what the first three leave open."""
    passed = {row["candidate"] for row in checks if row["status"] == "passed"}
    chosen = []
    for repo in repos:
        mine, per_file = [], {}
        for row in candidates:
            main = row["targets"].split(" ")[0]
            if row["repo"] == repo and row["candidate"] in passed and per_file.get(main, 0) < PER_FILE and len(mine) < PER_REPO:
                mine.append(row)
                per_file[main] = per_file.get(main, 0) + 1
        chosen += mine[: TOTAL - len(chosen)]
    return [{"task": f"U{i:02d}", **row} for i, row in enumerate(chosen, 1)]


def schedule_rows(tasks, seed=SEED):
    """Tasks in a seeded order within their repository, each task's three arms together in a
    seeded order, so a drift during the runs falls on every arm alike."""
    rnd = random.Random(seed)
    rows = []
    for repo in dict.fromkeys(task["repo"] for task in tasks):
        mine = [task["task"] for task in tasks if task["repo"] == repo]
        rnd.shuffle(mine)
        for task in mine:
            rows += [(task, arm) for arm in rnd.sample(ARMS, len(ARMS))]
    return [{"seq": i, "task": task, "arm": arm} for i, (task, arm) in enumerate(rows, 1)]


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "mine":
        return mine(sys.argv[2])
    if sys.argv[1:] == ["pick"]:
        return write_csv("s1-tasks.csv", TASK_FIELDS, pick_tasks(read_csv("s1-task-candidates.csv"), read_csv("s1-task-checks.csv"), REPOS))
    if sys.argv[1:] == ["schedule"]:
        return write_csv("s1-schedule.csv", ["seq", "task", "arm"], schedule_rows(read_csv("s1-tasks.csv")))
    if len(sys.argv) >= 5 and sys.argv[1] == "named":
        tree = git(sys.argv[2], "ls-tree", "-r", "--name-only", sys.argv[3]).splitlines()
        return print(json.dumps({path: tests_named_after(path, tree) for path in sys.argv[4:]}))
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
