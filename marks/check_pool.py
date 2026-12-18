"""Collect the pool of CHECK.md: marks introduced by sampled commits of the S3 dev
repositories, their state at HEAD, and marks the parent already had (for controls).

Usage: python3 check_pool.py <work dir> [workers] [--retry]
Writes check-pool.csv (ids and numbers only). Clones are removed as each repository finishes.
"""

from __future__ import annotations

import csv
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import marks
import marks_git

HERE = Path(__file__).resolve().parent
SINCE = "2025-06-01"
CUTOFF = "2026-06-15"
PER_REPO = 30
FIRST = {"js": 18, "py": 12}
KEPT_PER_COMMIT = 3
# `elsewhere`, `via` and `at_*` are filled from the retry on (CHECK.md, Amendment 2): the mark
# lives on in another function; how the later function was found and where it is.
FIELDS = ["repo", "sha", "head", "path", "source", "rule", "fn", "line", "start", "end", "count", "before", "moved", "read", "remains", "fixed", "deleted",
          "elsewhere", "via", "at_path", "at_start", "at_end"]


def repositories(retry: bool) -> list[str]:
    """Dev repositories of S3 in file order: the first 18 js and 12 py, or the rest for the retry."""
    seen: dict[str, str] = {}
    with open(HERE.parent / "s3" / "s3-sample.csv", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["role"] == "dev":
                seen.setdefault(row["repo"], row["group"])
    chosen: list[str] = []
    for group, first in FIRST.items():
        names = [repo for repo, g in seen.items() if g == group]
        chosen.extend(names[first:] if retry else names[:first])
    return chosen


def evenly(items: list[str], n: int) -> list[str]:
    if len(items) <= n:
        return items
    return [items[(i * len(items)) // n] for i in range(n)]


def sampled_commits(repo_dir: str) -> list[str]:
    """First-parent commits dated up to CUTOFF that have a parent in the clone, evenly spaced.
    The head itself is left out: its later state would be read at the same revision."""
    rows = [line.split("\t") for line in marks_git.git(repo_dir, "log", "--first-parent", "--format=%H\t%P\t%cI").splitlines()]
    known = {row[0] for row in rows}
    usable = [row[0] for row in rows[1:] if row[1] and row[1].split()[0] in known and row[2][:10] <= CUTOFF]
    return evenly(usable, PER_REPO)


def name_hash(name: str) -> str:
    return hashlib.sha1(name.encode()).hexdigest()[:10]


def kept_rows(repo_dir: str, sha: str, versions: list[tuple]) -> list[dict]:
    """Marks the parent version already had, in a function the commit changed."""
    rows: list[dict] = []
    for old, new, before, after in versions:
        if not before or not after:
            continue
        lines = marks_git.changed_lines(repo_dir, sha, old, new)
        had = {marks.key_of(mark) for mark in before["marks"]}
        spans = {span["name"]: span for span in after["functions"]}
        for mark in after["marks"]:
            span = spans.get(mark["fn"])
            if marks.key_of(mark) in had and span and any(span["start"] <= line <= span["end"] for line in lines):
                rows.append({"path": new, "rule": mark["rule"], "fn": mark["fn"], "line": mark["line"], "start": span["start"], "end": span["end"]})
                had.discard(marks.key_of(mark))
    return rows[:KEPT_PER_COMMIT]


def commit_rows(repo: str, repo_dir: str, sha: str, head: str, seen: marks_git.Versions) -> list[dict]:
    script = seen.script
    versions = marks_git.commit_versions(repo_dir, sha, script)
    if not versions:
        return []
    rows: list[dict] = []
    for record in marks_git.commit_marks(repo_dir, sha, script, versions, seen) or []:
        state, where = (None, marks_git.NOWHERE) if record["moved"] else marks_git.locate_later(repo_dir, sha, head, record, script, seen)
        found = {"via": where["via"], "at_path": where["path"], "at_start": where["start"], "at_end": where["end"]}
        rows.append({**record, "source": "introduced", "moved": int(record["moved"]), "read": int(state is not None), **(state or {}), **found})
    rows.extend({**row, "source": "kept"} for row in kept_rows(repo_dir, sha, versions))
    return [{**row, "repo": repo, "sha": sha, "head": head, "fn": name_hash(row["fn"])} for row in rows]


def repo_rows(repo: str, work: Path) -> tuple[str, str, list[dict]]:
    """(repository, status, rows). A repository that cannot be cloned or read is reported, not fatal."""
    repo_dir = str(work / repo.replace("/", "__"))
    try:
        subprocess.run(["git", "clone", "--quiet", "--single-branch", "--no-tags", f"--shallow-since={SINCE}", f"https://github.com/{repo}.git", repo_dir], check=True, capture_output=True, timeout=1200)
        head = marks_git.git(repo_dir, "rev-parse", "HEAD").strip()
        rows: list[dict] = []
        with marks.ScriptMarks() as script:
            seen = marks_git.Versions(repo_dir, script)
            commits = sampled_commits(repo_dir)
            for sha in commits:
                rows.extend(commit_rows(repo, repo_dir, sha, head, seen))
        return repo, f"ok {len(commits)} commits", rows
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, RuntimeError, OSError) as error:
        return repo, f"failed {type(error).__name__}", []
    finally:
        shutil.rmtree(repo_dir, ignore_errors=True)


def main(argv: list[str]) -> None:
    retry = "--retry" in argv
    args = [a for a in argv if a != "--retry"]
    work = Path(args[0])
    work.mkdir(parents=True, exist_ok=True)
    workers = int(args[1]) if len(args) > 1 else 4
    out = HERE / ("check-pool-retry.csv" if retry else "check-pool.csv")
    with ThreadPoolExecutor(workers) as pool, open(out, "w", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS, extrasaction="ignore", restval="")
        writer.writeheader()
        for repo, status, rows in pool.map(lambda repo: repo_rows(repo, work), repositories(retry)):
            print(repo, status, len(rows), flush=True)
            writer.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
