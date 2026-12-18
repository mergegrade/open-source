"""Mark tracker (stage 0 of the 12-18 plan): what a change introduced and what became of it.

A mark is one finding of the six deterministic rules (function over 60 lines, cognitive
complexity over 15, nesting over 4, type bypass, file over 400 lines, unused name), tied to a
function by its qualified name. The extractors (marks.mjs for script files, py_marks.py for
Python) give a file version's marks; this module compares versions, the same way for every
language, and reads no repository itself.

  introduced(before, after, lines, moved_hashes)  marks a change put on its changed lines
  state_later(record, later)                      remains / fixed / deleted in a later version

marks_git adds what needs the repository: a function found again by its code under another
name or in another file, and a mark that lives on elsewhere.

Known limits, measured by the reader check before any experiment uses the tool: a mark that
appears on lines the change did not touch (an unused variable left behind by deleting its only use)
is not counted as introduced, as in arXiv 2603.28592; several marks of one rule in one function
are tracked as a count, with the marks that were there first assumed to stand longest.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import py_marks

FILE_SCOPE = "<file>"
TOP_SCOPE = "<top>"
UNUSED = "unusedVars"
WHOLE_FILE = "longFiles"
# Rules about a whole function: any changed line of the function counts as touching the mark.
WHOLE_FUNCTION = frozenset({"cognitiveViolations", "longFunctions"})
RULES = ("longFunctions", "cognitiveViolations", "deepNesting", "explicitAny", "longFiles", "unusedVars")
SCRIPT_SUFFIXES = frozenset({".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"})
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)
HERE = Path(__file__).resolve().parent

FileMarks = dict
Record = dict


def added_lines(diff: str) -> set[int]:
    """Line numbers of the new version that a unified diff added or changed."""
    lines: set[int] = set()
    for start, count in HUNK.findall(diff):
        lines.update(range(int(start), int(start) + (1 if count == "" else int(count))))
    return lines


def key_of(item: dict) -> tuple[str, str, str]:
    return (item["rule"], item["fn"], item["detail"])


def _grouped(items: list[dict], key) -> dict:
    groups: dict = {}
    for item in items:
        groups.setdefault(key(item), []).append(item)
    return groups


def _overlaps(lines: set[int], start: int, end: int) -> bool:
    return any(line in lines for line in range(start, end + 1))


def _on_changed_lines(mark: dict, spans: dict, lines: set[int]) -> bool:
    """The whole function for whole-function rules, any line for the file rule, the mark's own
    lines otherwise."""
    if mark["rule"] == WHOLE_FILE:
        return bool(lines)
    own = _overlaps(lines, mark["line"], mark["endLine"])
    if mark["rule"] not in WHOLE_FUNCTION or mark["fn"] not in spans:
        return own
    return any(_overlaps(lines, span["start"], span["end"]) for span in spans[mark["fn"]])


def _moved(mark: dict, spans: dict, moved_hashes: frozenset[str] | set[str]) -> bool:
    """The mark came along with a function whose body already existed before the change."""
    if mark["fn"] in (FILE_SCOPE, TOP_SCOPE):
        return False
    if mark["rule"] == UNUSED and mark["fn"].split(".")[-1] == mark["detail"]:
        return False
    return any(span["hash"] in moved_hashes for span in spans.get(mark["fn"], []))


def _net_increase(before: list[dict], after: list[dict]) -> dict[tuple[str, str], int]:
    """How many more marks of a rule a function has after the change, whatever their detail.
    An unused variable that was only renamed is a new detail and no new mark."""
    room: dict[tuple[str, str], int] = {}
    for sign, marks in ((1, after), (-1, before)):
        for mark in marks:
            room[(mark["rule"], mark["fn"])] = room.get((mark["rule"], mark["fn"]), 0) + sign
    return room


def introduced(before: FileMarks | None, after: FileMarks, lines: set[int], moved_hashes: frozenset[str] | set[str] = frozenset()) -> list[Record]:
    """The marks a change introduced. For each (rule, function, detail) the count went up
    against the parent version (`before`, None for a file the change created), and that many
    marks sit on lines the change added, and the function has that many more marks of the rule
    in all (a renamed detail is no new mark). `moved` is set when the function's body hash is among
    `moved_hashes` (functions of the parent versions of the change's files): the change moved or
    renamed the mark and did not write it. `line` is the first such mark's line, `start` and
    `end` the lines of its function (of the mark itself outside any function), `hash` and `local`
    that function's body hash and own name."""
    old = _grouped((before or {}).get("marks", []), key_of)
    spans = _grouped(after["functions"], lambda span: span["name"])
    room = _net_increase((before or {}).get("marks", []), after["marks"])
    records: list[Record] = []
    for key, marks in _grouped(after["marks"], key_of).items():
        rule, fn, detail = key
        had = len(old.get(key, []))
        touched = sum(1 for mark in marks if _on_changed_lines(mark, spans, lines))
        count = min(len(marks) - had, touched, room[(rule, fn)])
        if count <= 0:
            continue
        room[(rule, fn)] -= count
        first = next(mark for mark in marks if _on_changed_lines(mark, spans, lines))
        span = next((s for s in spans.get(fn, []) if s["start"] <= first["line"] <= s["end"]), None)
        where = {"line": first["line"], "start": span["start"] if span else first["line"], "end": span["end"] if span else first["endLine"],
                 "hash": span["hash"] if span else "", "local": span.get("local", "") if span else ""}
        records.append({"rule": rule, "fn": fn, "detail": detail, "count": count, "before": had, "moved": _moved(marks[0], spans, moved_hashes), **where})
    return records


def is_function(record: Record) -> bool:
    return record["fn"] not in (FILE_SCOPE, TOP_SCOPE)


def same_function(record: Record, version: FileMarks) -> str | None:
    """The name in `version` of the function a record is about: the same qualified name, or
    else a function with the same body hash (it was renamed or its scope was, nothing else).
    None when neither is there. Looser matches need the code and are made in marks_git."""
    if any(span["name"] == record["fn"] for span in version["functions"]):
        return record["fn"]
    same_body = [span["name"] for span in version["functions"] if record.get("hash") and span["hash"] == record["hash"]]
    return same_body[0] if same_body else None


def state_later(record: Record, later: FileMarks | None, name: str | None = None) -> dict[str, int]:
    """What became of introduced marks in a later version (None: the file is gone). Deleted
    means the file or the function no longer exists; it is counted apart and never as fixed.
    Otherwise the marks that were there before the change are assumed to stand first, so of
    `count` introduced marks `later count - before` remain (between 0 and count). `name` is the
    function's name in the later version when the caller has found it another way; `elsewhere`
    is always 0 here and is set by marks_git when the mark lives on in another function."""
    gone = {"remains": 0, "fixed": 0, "deleted": record["count"], "elsewhere": 0}
    if later is None:
        return gone
    here = record["fn"]
    if is_function(record):
        here = name or same_function(record, later)
        if here is None:
            return gone
    now = sum(1 for mark in later["marks"] if (mark["rule"], mark["fn"], mark["detail"]) == (record["rule"], here, record["detail"]))
    remains = max(0, min(record["count"], now - record["before"]))
    return {"remains": remains, "fixed": record["count"] - remains, "deleted": 0, "elsewhere": 0}


def language_of(path: str) -> str | None:
    suffix = Path(path).suffix.lower()
    if suffix == ".py":
        return "python"
    return "script" if suffix in SCRIPT_SUFFIXES else None


class ScriptMarks:
    """One `node marks.mjs --batch` process, asked one file at a time."""

    def __init__(self, node: str = "node") -> None:
        self._process = subprocess.Popen([node, str(HERE / "marks.mjs"), "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def marks(self, file: str, path: str) -> FileMarks:
        assert self._process.stdin and self._process.stdout
        self._process.stdin.write(json.dumps({"id": 0, "file": file, "path": path}) + "\n")
        self._process.stdin.flush()
        line = self._process.stdout.readline()
        if not line:
            raise RuntimeError("marks.mjs stopped; run it by hand on the file to see why")
        return json.loads(line)

    def close(self) -> None:
        for stream in (self._process.stdin, self._process.stdout):
            if stream:
                stream.close()
        self._process.wait(timeout=30)

    def __enter__(self) -> "ScriptMarks":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def marks_of_file(file: str, path: str, script: ScriptMarks) -> FileMarks | None:
    """The marks of a file on disk that had `path` in its repository; None for a language the
    tracker does not read."""
    language = language_of(path)
    if language == "python":
        return py_marks.marks_of(Path(file).read_text(encoding="utf-8", errors="replace"))
    return script.marks(file, path) if language == "script" else None
