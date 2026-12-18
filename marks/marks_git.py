"""The mark tracker applied to a Git checkout: what one commit introduced, and the state of
those marks at a later revision. Reads the repository with plain git commands and writes
nothing to it. A commit is compared with its first parent.

A function is the same one later when it has the same qualified name or the same body. When
neither is found, or the mark is gone from it, the function's longest lines are searched in the
whole revision (CHECK.md, Amendment 2): a function that holds two of them holds the code, so
the function was renamed or moved, or the marked code was moved out into it.
"""

from __future__ import annotations

import functools
import re
import subprocess
import tempfile
from pathlib import Path

import marks

MAX_FILES = 50
MAX_BYTES = 400_000
# Probes: the longest distinct lines of a function, searched as fixed strings.
PROBES = 3
PROBE_MIN = 25
PROBE_MAX = 200
HOLDS = 2
HOLDER_PATHS = 5
CODE_GLOBS = ["*.ts", "*.tsx", "*.js", "*.jsx", "*.mjs", "*.cjs", "*.py"]
# Vendored and built code is not where a project's function went.
VENDORED = ["node_modules", ".yarn", "dist", "build", "vendor", "third_party", ".next", "out"]
NOT_SEARCHED = [f":(exclude,glob)**/{name}/**" for name in VENDORED] + [":(exclude,glob)**/*.min.js"]
NOWHERE = {"via": "none", "path": "", "start": "", "end": ""}
# A callback named by its position among its siblings (`then()#2`): the name moves when a
# sibling is added, so the same name later may be another function.
POSITIONAL = re.compile(r"#\d+(\.|$)")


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


class Versions:
    """File versions of one repository, each read once."""

    def __init__(self, repo: str, script: marks.ScriptMarks) -> None:
        self.repo, self.script = repo, script
        self._seen: dict[tuple[str, str], dict | None] = {}

    def at(self, rev: str, path: str | None) -> dict | None:
        if path is None:
            return None
        if (rev, path) not in self._seen:
            self._seen[(rev, path)] = version_marks(self.repo, rev, path, self.script)
        return self._seen[(rev, path)]

    def spans(self, rev: str, path: str) -> list[dict]:
        return (self.at(rev, path) or {}).get("functions", [])


def lines_of(text: str) -> list[str]:
    """Lines as Git and the linters count them: split on newlines only. str.splitlines also
    breaks on form feeds and other separators, which would shift every later line number."""
    return [line.rstrip("\r") for line in text.split("\n")]


def probes_of(lines: list[str]) -> list[str]:
    """Up to PROBES longest distinct lines of a piece of code, trimmed; none shorter than
    PROBE_MIN characters (too common) or longer than PROBE_MAX (minified)."""
    kept = {line.strip() for line in lines if PROBE_MIN <= len(line.strip()) <= PROBE_MAX}
    return sorted(kept, key=lambda line: (-len(line), line))[:PROBES]


def function_probes(repo: str, rev: str, path: str, start: int, end: int) -> list[str]:
    done = subprocess.run(["git", "-C", repo, "show", f"{rev}:{path}"], capture_output=True, check=False)
    if done.returncode != 0:
        return []
    return probes_of(lines_of(done.stdout.decode("utf-8", errors="replace"))[start - 1 : end])


def probe_hits(repo: str, rev: str, probes: list[str]) -> dict[str, dict[int, set[int]]]:
    """path -> line -> the probes found on that line, over the code files of a revision."""
    return _probe_hits(repo, rev, tuple(probes))


@functools.lru_cache(maxsize=64)
def _probe_hits(repo: str, rev: str, probes: tuple[str, ...]) -> dict[str, dict[int, set[int]]]:
    patterns = [arg for probe in probes for arg in ("-e", probe)]
    done = subprocess.run(["git", "-C", repo, "grep", "-n", "-z", "-F", *patterns, rev, "--", *CODE_GLOBS, *NOT_SEARCHED], capture_output=True, check=False)
    hits: dict[str, dict[int, set[int]]] = {}
    for row in done.stdout.decode("utf-8", errors="replace").split("\n"):
        parts = row.split("\0", 2)
        if len(parts) != 3 or not parts[1].isdigit():
            continue
        found = {index for index, probe in enumerate(probes) if probe in parts[2]}
        if found:
            hits.setdefault(parts[0].split(":", 1)[1], {})[int(parts[1])] = found
    return hits


def _probes_in(lines: dict[int, set[int]], start: int, end: int) -> int:
    return len({probe for line, found in lines.items() if start <= line <= end for probe in found})


def holders(repo: str, rev: str, probes: list[str], spans_at, skip: tuple[str | None, str | None] = (None, None)) -> list[dict]:
    """Functions of a revision that hold at least HOLDS of the probes: per file the one that
    holds the most (the shortest of those), over the HOLDER_PATHS files with the most probes,
    best first. `spans_at(rev, path)` gives a file version's functions; `skip` is a (path,
    name) that does not count, the function the probes came from."""
    if len(probes) < HOLDS:
        return []
    hits = probe_hits(repo, rev, probes)
    ranked = sorted(hits, key=lambda path: (-_probes_in(hits[path], 0, 10**9), path))[:HOLDER_PATHS]
    found: list[dict] = []
    for path in ranked:
        held = [(_probes_in(hits[path], span["start"], span["end"]), span) for span in spans_at(rev, path) if (path, span["name"]) != skip]
        held = [(count, span) for count, span in held if count >= HOLDS]
        if held:
            count, span = min(held, key=lambda pair: (-pair[0], pair[1]["end"] - pair[1]["start"]))
            found.append({"path": path, "probes": count, **span})
    return sorted(found, key=lambda holder: -holder["probes"])


def _count(version: dict | None, rule: str, fn: str, detail: str) -> int:
    return sum(1 for mark in (version or {}).get("marks", []) if (mark["rule"], mark["fn"], mark["detail"]) == (rule, fn, detail))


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


def came_from_elsewhere(repo: str, sha: str, record: dict, old: str | None, versions: list[tuple], seen: Versions) -> bool:
    """The commit moved or renamed code that already had the mark: in the parent revision a
    function holds the longest lines of the marked function and carries the mark, and the
    commit took the mark away from it (its file is gone or it carries fewer). A holder the
    commit left as it was is a copy's source, and a copy is new code."""
    probes = function_probes(repo, sha, record["path"], record["start"], record["end"])
    after_of = {before_path: (after_path, after) for before_path, after_path, _, after in versions if before_path}
    for holder in holders(repo, f"{sha}^", probes, seen.spans, skip=(old, record["fn"])):
        if holder["path"] not in after_of:
            continue
        key = (record["rule"], holder["name"], record["detail"])
        had = _count(seen.at(f"{sha}^", holder["path"]), *key)
        if had > _count(after_of[holder["path"]][1], *key):
            return True
    return False


def commit_marks(repo: str, sha: str, script: marks.ScriptMarks, versions: list[tuple] | None = None, seen: Versions | None = None) -> list[dict] | None:
    """The marks a commit introduced against its first parent, each with its file path. None
    for a bulk change. A file whose parent version cannot be read is skipped. `versions` may be
    passed by a caller that already has commit_versions' answer. `moved` is set for a mark that
    came with code the commit moved or renamed: the same body (moved_hashes) or, for a changed
    body, the function's longest lines (came_from_elsewhere)."""
    versions = versions or commit_versions(repo, sha, script)
    if versions is None:
        return None
    seen = seen or Versions(repo, script)
    moved = moved_hashes(versions)
    records: list[dict] = []
    for old, new, before, after in versions:
        if after is None or (old is not None and before is None):
            continue
        for record in marks.introduced(before, after, changed_lines(repo, sha, old, new), moved):
            record = {"path": new, **record}
            if not record["moved"] and marks.is_function(record):
                record["moved"] = came_from_elsewhere(repo, sha, record, old, versions, seen)
            records.append(record)
    return records


def path_at(repo: str, sha: str, rev: str, path: str) -> str | None:
    """Where a file of `sha` is at `rev`: the same path, the path Git's rename detection gives
    between the two revisions, or None when it is gone."""
    for status, old, new in changed_files(repo, sha, rev):
        if old == path:
            return new if status in "MRT" else None
    return path


def _where(via: str, path: str | None, version: dict | None, name: str | None) -> dict:
    span = next((span for span in (version or {}).get("functions", []) if span["name"] == name), None)
    return {"via": via, "path": path or "", "start": span["start"] if span else "", "end": span["end"] if span else ""}


def _same_local(record: dict, earlier: dict | None, later: dict) -> str | None:
    """The one function of the later file with the record's own name, when the earlier file
    also had just one: its scope was renamed and its body changed."""
    def named(version: dict | None) -> list[str]:
        return [span["name"] for span in (version or {}).get("functions", []) if record.get("local") and span.get("local") == record["local"]]
    mine, theirs = named(earlier), named(later)
    return theirs[0] if len(mine) == 1 and len(theirs) == 1 else None


def _moved_holders(repo: str, sha: str, rev: str, record: dict, skip: tuple, seen: Versions, probes: list[str]) -> list[dict]:
    """Functions at `rev` that hold the marked function's longest lines and did not already
    hold them at `sha` (a sibling with the same lines is where the code was, not where it went)."""
    found = holders(repo, rev, probes, seen.spans, skip=skip)
    if not found:
        return []
    siblings = {holder.get("local") or holder["name"] for holder in holders(repo, sha, probes, seen.spans, skip=(record["path"], record["fn"]))}
    return [holder for holder in found if (holder.get("local") or holder["name"]) not in siblings]


def locate_later(repo: str, sha: str, rev: str, record: dict, script: marks.ScriptMarks, seen: Versions | None = None) -> tuple[dict[str, int] | None, dict]:
    """The state at `rev` of marks `sha` introduced, and where the function was found: `via`
    name, hash (same body), local (same own name, alone in the file), code (its longest lines)
    or none, with that function's path and lines. The state is None when the later file cannot
    be read (does not parse, too large), which is not the same as fixed or deleted.

    `elsewhere` counts marks that are gone from the function, or whose function is gone, while
    another function holds the code and carries the same mark: not fixed and not deleted. A
    name that is only a position (POSITIONAL) is not trusted when that function holds none of
    the longest lines and another function does."""
    seen = seen or Versions(repo, script)
    path = path_at(repo, sha, rev, record["path"])
    later = seen.at(rev, path)
    if path is not None and later is None:
        return None, NOWHERE
    if not marks.is_function(record):
        return marks.state_later(record, later), {**NOWHERE, "via": "scope", "path": path or ""}
    name = marks.same_function(record, later) if later else None
    state = marks.state_later(record, later, name)
    where = _where("name" if name == record["fn"] else "hash", path, later, name) if name else NOWHERE
    positional = name == record["fn"] and bool(POSITIONAL.search(name))
    if name and state["fixed"] == 0 and not positional:
        return state, where
    probes = function_probes(repo, sha, record["path"], record["start"], record["end"])
    moved = _moved_holders(repo, sha, rev, record, (path, name), seen, probes)
    if positional and moved and not _probes_in(probe_hits(repo, rev, probes).get(path or "", {}), where["start"], where["end"]):
        # The function of that position holds none of the lines and another function does.
        name, state, where = None, marks.state_later(record, None), NOWHERE
    if name and state["fixed"] == 0:
        return state, where
    carried = [(holder, _count(seen.at(rev, holder["path"]), record["rule"], holder["name"], record["detail"])) for holder in moved]
    if name:
        # A holder that had the mark at `sha` under the same path and name carries its own.
        fresh = [count for holder, count in carried if _count(seen.at(sha, holder["path"]), record["rule"], holder["name"], record["detail"]) == 0]
        alive = min(state["fixed"], sum(fresh))
        return {**state, "fixed": state["fixed"] - alive, "elsewhere": alive}, where
    if carried:
        holder, count = carried[0]
        alive = min(record["count"], count)
        counts = {"remains": 0, "fixed": record["count"] - alive, "deleted": 0, "elsewhere": alive}
        return counts, {"via": "code", "path": holder["path"], "start": holder["start"], "end": holder["end"]}
    local = _same_local(record, seen.at(sha, record["path"]), later) if later else None
    if local:
        return marks.state_later(record, later, local), _where("local", path, later, local)
    return state, NOWHERE


def record_state(repo: str, sha: str, rev: str, record: dict, script: marks.ScriptMarks, seen: Versions | None = None) -> dict[str, int] | None:
    """locate_later's state alone."""
    return locate_later(repo, sha, rev, record, script, seen)[0]
