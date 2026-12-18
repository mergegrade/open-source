"""Collects the later history of every T4 event file. Writes t4-files.csv and t4-commits.csv.

One shallow clone per repository (removed afterwards), default branch, first-parent history.
Only identifiers, dates, counts and flags are written. See PREREGISTRATION-T4.md.
Usage: python3 t4_collect.py [work dir] [workers]
"""
import csv
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import t4_history as history

HERE = Path(__file__).resolve().parent
SINCE = "2023-12-25"
CLONE_SECONDS = 1800
FILE_FIELDS = ["set", "pair", "group", "repo", "sha", "path", "status", "event_date",
               "members", "n_before", "n_after"]
COMMIT_FIELDS = ["set", "pair", "group", "window", "order", "sha", "date", "lines",
                 "commit_files", "other_sources", "fix", "revert", "rework"]


def git(folder, *args, check=True):
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, timeout=CLONE_SECONDS)
    if check and done.returncode != 0:
        raise RuntimeError(done.stderr.decode("utf-8", "replace")[-300:])
    return done.stdout.decode("utf-8", "replace")


def clone(repo, folder):
    subprocess.run(
        ["git", "clone", "--quiet", "--single-branch", "--no-tags", f"--shallow-since={SINCE}",
         f"https://github.com/{repo}.git", str(folder)],
        check=True, capture_output=True, timeout=CLONE_SECONDS)


def read_history(folder):
    raw = git(folder, "log", "--first-parent", "--diff-merges=first-parent", "-M", "-z", "--numstat",
              f"--format={history.LOG_FORMAT}")
    return list(reversed(history.parse_log(raw)))  # oldest first


def members_of(folder, commits, event, path):
    """Source files the event added that received lines the event deleted from the file."""
    sha = commits[event]["sha"]
    earlier = next((old for _, old, new in commits[event]["files"] if new == path), path)
    added = [name for name in git(folder, "diff", "--name-only", "--diff-filter=A", f"{sha}^", sha).splitlines()
             if history.is_source(name) and name != path][:history.MEMBER_FILES]
    if not added:
        return []
    diff = git(folder, "diff", "--no-color", "-U0", "-M", f"{sha}^", sha, "--", earlier, path)
    deleted = "\n".join(line[1:] for line in diff.splitlines()
                        if line.startswith("-") and not line.startswith("---"))
    texts = {name: git(folder, "show", f"{sha}:{name}", check=False) for name in added}
    return history.family_members(deleted, texts)


def measure(folder, commits, index_of, event_row):
    file_row = {key: event_row[key] for key in ("set", "pair", "group", "repo", "sha", "path")}
    event = index_of.get(event_row["sha"])
    if event is None or event == 0:  # not on the first-parent history, or at the shallow boundary
        return {**file_row, "status": "event_missing"}, []
    members = members_of(folder, commits, event, event_row["path"])
    touched = history.family_touches(commits, event, event_row["path"], members)
    rows = history.window_rows(commits, event, touched)
    file_row.update(status="ok", event_date=commits[event]["date"].date().isoformat(), members=len(members),
                    n_before=sum(1 for row in rows if row["window"] == "before"),
                    n_after=sum(1 for row in rows if row["window"] == "after"))
    ids = {key: event_row[key] for key in ("set", "pair", "group")}
    return file_row, [{**ids, **row} for row in rows]


def collect_repo(repo, events, work):
    folder = work / repo.replace("/", "__")
    shutil.rmtree(folder, ignore_errors=True)
    try:
        clone(repo, folder)
        commits = read_history(folder)
        index_of = {commit["sha"]: index for index, commit in enumerate(commits)}
        measured = [measure(folder, commits, index_of, event) for event in events]
    except (subprocess.SubprocessError, RuntimeError, OSError) as error:
        print(f"{repo}: failed ({type(error).__name__})", flush=True)
        failed = [{**{key: event[key] for key in ("set", "pair", "group", "repo", "sha", "path")},
                   "status": "clone_failed"} for event in events]
        return failed, []
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print(f"{repo}: {len(commits)} changes, {len(events)} events", flush=True)
    return [file_row for file_row, _ in measured], [row for _, rows in measured for row in rows]


def write(path, fields, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n", restval="")
        writer.writeheader()
        writer.writerows(rows)


def main(argv):
    work = Path(argv[1]) if len(argv) > 1 else Path("/tmp/t4-work")
    workers = int(argv[2]) if len(argv) > 2 else 4
    work.mkdir(parents=True, exist_ok=True)
    with open(HERE / "t4-events.csv", encoding="utf-8", newline="") as handle:
        events = list(csv.DictReader(handle))
    by_repo = {}
    for event in events:
        by_repo.setdefault(event["repo"], []).append(event)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda item: collect_repo(item[0], item[1], work), sorted(by_repo.items())))
    order = {(e["set"], e["pair"], e["group"]): position for position, e in enumerate(events)}
    files = sorted((row for file_rows, _ in results for row in file_rows),
                   key=lambda row: order[(row["set"], row["pair"], row["group"])])
    commits = sorted((row for _, commit_rows in results for row in commit_rows),
                     key=lambda row: (order[(row["set"], row["pair"], row["group"])], row["window"], row["order"]))
    write(HERE / "t4-files.csv", FILE_FIELDS, files)
    write(HERE / "t4-commits.csv", COMMIT_FIELDS, commits)
    print(f"{len(files)} files ({sum(1 for row in files if row['status'] == 'ok')} ok), {len(commits)} window changes")


if __name__ == "__main__":
    main(sys.argv)
