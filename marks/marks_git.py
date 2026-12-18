"""The mark tracker applied to a Git checkout: what one commit introduced, and the state of
those marks at a later revision. Reads the repository with plain git commands and writes
nothing to it. A commit is compared with its first parent.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import marks

MAX_FILES = 50
MAX_BYTES = 400_000


def git(repo: str, *args: str) -> str:
    done = subprocess.run(["git", "-C", repo, *args], capture_output=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])} failed: {done.stderr.decode(errors='replace').strip()[:200]}")
    return done.stdout.decode("utf-8", errors="replace")


def changed_files(repo: str, old: str, new: str) -> list[tuple[str, str | None, str | None]]:
    """(status letter, path in old, path in new) for every file that differs, renames followed."""
    rows: list[tuple[str, str | None, str | None]] = []
    fields = git(repo, "diff", "--name-status", "-M", "-z", old, new).split("\0")
    index = 0
    while index < len(fields) and fields[index]:
        status = fields[index][0]
        if status in "RC":
            rows.append((status, fields[index + 1], fields[index + 2]))
            index += 3
            continue
        path = fields[index + 1]
        rows.append((status, None if status == "A" else path, None if status == "D" else path))
        index += 2
    return rows


def version_marks(repo: str, rev: str, path: str | None, script: marks.ScriptMarks) -> dict | None:
    """The marks of a file at a revision; None for no file, an unread language, a file over
    MAX_BYTES or one that does not parse."""
    if path is None or marks.language_of(path) is None:
        return None
    done = subprocess.run(["git", "-C", repo, "show", f"{rev}:{path}"], capture_output=True, check=False)
    if done.returncode != 0 or len(done.stdout) > MAX_BYTES:
        return None
    with tempfile.NamedTemporaryFile(suffix=Path(path).suffix) as handle:
        handle.write(done.stdout)
        handle.flush()
        found = marks.marks_of_file(handle.name, path, script)
    return None if found is None or found["parseError"] else found


def moved_hashes(versions: list[tuple]) -> set[str]:
    """Body hashes that existed before the commit and are not more numerous after it, over all
    files the commit changed: such a function was kept, moved or renamed. A body that became
    more numerous was copied, and a copy is new code."""
    counts: dict[str, int] = {}
    for _, _, before, after in versions:
        for sign, found in ((1, before), (-1, after)):
            for span in (found or {}).get("functions", []):
                counts[span["hash"]] = counts.get(span["hash"], 0) + sign
    seen = {span["hash"] for _, _, before, _ in versions for span in (before or {}).get("functions", [])}
    return {digest for digest in seen if counts[digest] >= 0}


def commit_versions(repo: str, sha: str, script: marks.ScriptMarks) -> list[tuple] | None:
    """(path before, path after, marks before, marks after) for every file a commit changed
    against its first parent. None when it touches more than MAX_FILES files (a bulk change)."""
    files = changed_files(repo, f"{sha}^", sha)
    if len(files) > MAX_FILES:
        return None
    return [(old, new, version_marks(repo, f"{sha}^", old, script), version_marks(repo, sha, new, script)) for _, old, new in files]


def changed_lines(repo: str, sha: str, old: str | None, new: str) -> set[int]:
    diff = git(repo, "diff", "-U0", "-M", f"{sha}^", sha, "--", *[p for p in (old, new) if p])
    return marks.added_lines(diff)


def commit_marks(repo: str, sha: str, script: marks.ScriptMarks, versions: list[tuple] | None = None) -> list[dict] | None:
    """The marks a commit introduced against its first parent, each with its file path. None
    for a bulk change. A file whose parent version cannot be read is skipped. `versions` may be
    passed by a caller that already has commit_versions' answer."""
    versions = versions or commit_versions(repo, sha, script)
    if versions is None:
        return None
    moved = moved_hashes(versions)
    records: list[dict] = []
    for old, new, before, after in versions:
        if after is None or (old is not None and before is None):
            continue
        for record in marks.introduced(before, after, changed_lines(repo, sha, old, new), moved):
            records.append({"path": new, **record})
    return records


def path_at(repo: str, sha: str, rev: str, path: str) -> str | None:
    """Where a file of `sha` is at `rev`: the same path, the path Git's rename detection gives
    between the two revisions, or None when it is gone."""
    for status, old, new in changed_files(repo, sha, rev):
        if old == path:
            return new if status in "MRT" else None
    return path


def record_state(repo: str, sha: str, rev: str, record: dict, script: marks.ScriptMarks) -> dict[str, int] | None:
    """The state at `rev` of marks `sha` introduced. None when the later file cannot be read
    (does not parse, too large), which is not the same as fixed or deleted."""
    path = path_at(repo, sha, rev, record["path"])
    if path is None:
        return marks.state_later(record, None)
    later = version_marks(repo, rev, path, script)
    return None if later is None else marks.state_later(record, later)
