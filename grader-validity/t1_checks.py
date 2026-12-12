#!/usr/bin/env python3
"""T1 (T1-PREREGISTRATION.md): deterministic checks on a GoodCodeBench patch, no build.

    uv run -q --python 3.12 --with pygments==2.19.2 --with lizard==1.17.31 \
        python3 t1_checks.py <goodcodebench-data> <patches-dir> dev|test
    → appends rows to t1-checks.csv (numbers only; no source or patch text is written)

<patches-dir> is gate1_1258_patches.tar.gz unpacked (patches/<model>/<task>.patch).
"""
import csv
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import lizard
from pygments.lexers import TextLexer, get_lexer_for_filename
from pygments.token import Comment, Keyword, Name, Text, Whitespace
from pygments.util import ClassNotFound

HERE = Path(__file__).resolve().parent
OUT = HERE / "t1-checks.csv"
WINDOW = 50  # tokens per duplicate window (jscpd's default minimum)
CHECKS = ["dup", "leftover", "unused", "scope", "cc"]
# Checks counted twice when they match the task's concern (fixed in the preregistration).
CONCERN = {"duplication": {"dup"}, "complexity": {"cc"}, "modularity": {"leftover", "scope"}, "api_design": {"leftover", "unused"}}
FIELDS = ["model", "task", "phase", "category", "files", "added", "deleted", "dup", "leftover", "unused", "scope", "cc",
          "cc_before", "cc_after", "h8", "h9", "error"]
TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|specs?|testing)/|(^|/)test_[^/]*$|_test\.[^/]+$|\.(test|spec)\.[^/]+$|(Test|Tests|Spec|Specs)\.[^/.]+$")


def is_test_path(path: str) -> bool:
    return bool(TEST_PATH.search(path))


# ---------- diff parsing ----------

@dataclass
class FileDiff:
    path: str  # new path, or old path for a deletion
    added: list[tuple[int, str]] = field(default_factory=list)  # (new line number, text)
    removed: list[str] = field(default_factory=list)
    context: list[str] = field(default_factory=list)
    hunks_new: list[list[tuple[str, str]]] = field(default_factory=list)  # per hunk: (kind ' '/'+', text) on the new side
    hunks_old: list[list[tuple[str, str]]] = field(default_factory=list)  # per hunk: (kind ' '/'-', text) on the old side


def parse_patch(text: str) -> list[FileDiff]:
    files: list[FileDiff] = []
    cur: FileDiff | None = None
    new_no = 0
    in_hunk = False
    for line in text.split("\n"):
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(\S+) b/(\S+)", line)
            cur = FileDiff(path=m.group(2) if m else line.split()[-1])
            files.append(cur)
            in_hunk = False
            continue
        if cur is None:
            continue
        if line.startswith("+++ ") and not in_hunk:
            p = line[4:].strip()
            if p != "/dev/null":
                cur.path = p[2:] if p.startswith("b/") else p
            continue
        if line.startswith("--- ") and not in_hunk:
            p = line[4:].strip()
            if p != "/dev/null" and cur.path is None:
                cur.path = p[2:] if p.startswith("a/") else p
            continue
        m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if m:
            new_no = int(m.group(1))
            in_hunk = True
            cur.hunks_new.append([])
            cur.hunks_old.append([])
            continue
        if not in_hunk:
            continue
        if line.startswith("+"):
            cur.added.append((new_no, line[1:]))
            cur.hunks_new[-1].append(("+", line[1:]))
            new_no += 1
        elif line.startswith("-"):
            cur.removed.append(line[1:])
            cur.hunks_old[-1].append(("-", line[1:]))
        elif line.startswith(" ") or line == "":
            body = line[1:] if line else ""
            cur.context.append(body)
            cur.hunks_new[-1].append((" ", body))
            cur.hunks_old[-1].append((" ", body))
            new_no += 1
        elif line.startswith("\\"):
            continue
        else:
            in_hunk = False
    return files


# ---------- tokens ----------

def lexer_for(path: str):
    try:
        return get_lexer_for_filename(PurePosixPath(path).name, stripnl=False, ensurenl=False)
    except ClassNotFound:
        return TextLexer(stripnl=False, ensurenl=False)


def tokens_by_line(path: str, lines: list[str]) -> list[list[tuple[object, str]]]:
    """Lex lines as one block (so multi-line constructs lex correctly); return the tokens of each line."""
    out: list[list[tuple[object, str]]] = [[] for _ in lines]
    if not lines:
        return out
    i = 0
    for ttype, value in lexer_for(path).get_tokens("\n".join(lines)):
        parts = value.split("\n")
        for j, part in enumerate(parts):
            if j:
                i += 1
            if part and i < len(out):
                out[i].append((ttype, part))
    return out


def significant(ttype, value: str) -> bool:
    return not (ttype in Comment or ttype in Whitespace or (ttype in Text and not value.strip()))


def names(toks) -> list[str]:
    return [v for t, v in toks if t in Name]


DEF_KEYWORDS = {"func", "fn", "fun", "def", "function", "class", "struct", "enum", "trait", "interface", "type", "record",
                "object", "module", "union", "proc"}


def definitions(toks) -> list[str]:
    """Names defined on one line, by a rule that is the same for every language (lexers tag definitions unevenly):
    a name right after a definition keyword (func, fn, def, class, struct, ...); a name followed by "(" whose previous
    token is a name or a type keyword (C-family methods: `int Old(`, `Foo Old(`); a name followed by "(" after ")" on
    a line that starts with `func` (Go methods with a receiver)."""
    sig = [(t, v.strip()) for t, v in toks if significant(t, v)]
    out = []
    for i, (t, v) in enumerate(sig):
        if t not in Name:
            continue
        prev_t, prev_v = sig[i - 1] if i else (None, "")
        nxt_v = sig[i + 1][1] if i + 1 < len(sig) else ""
        if prev_v in DEF_KEYWORDS:
            out.append(v)
        elif nxt_v.startswith("(") and prev_t is not None and (prev_t in Name or prev_t in Keyword.Type):
            out.append(v)
        elif nxt_v.startswith("(") and prev_v == ")" and sig[0][1] == "func":
            out.append(v)
    return out


# ---------- checks ----------

def side_tokens(fd: FileDiff, hunks, mark: str):
    """For each hunk side, lex its lines together and split tokens into marked (added/removed) and context lines."""
    marked, ctx = [], []
    for h in hunks:
        toks = tokens_by_line(fd.path, [t for _, t in h])
        for (kind, _), lt in zip(h, toks):
            (marked if kind == mark else ctx).append(lt)
    return marked, ctx


def window_hashes(seq: list[str]) -> list[str]:
    return [hashlib.sha1("\x00".join(seq[i:i + WINDOW]).encode()).hexdigest() for i in range(len(seq) - WINDOW + 1)]


def run_checks(patch: str, reviewed_file: str, before_text: str | None, after_text: str | None) -> dict:
    files = parse_patch(patch)
    added = sum(len(f.added) for f in files)
    deleted = sum(len(f.removed) for f in files)

    # Per file: tokens on added, removed and context lines.
    add_toks, rem_toks, ctx_new_toks = {}, {}, {}
    for f in files:
        a, c = side_tokens(f, f.hunks_new, "+")
        r, _ = side_tokens(f, f.hunks_old, "-")
        add_toks[f.path], ctx_new_toks[f.path], rem_toks[f.path] = a, c, r

    # Reviewed after file, lexed whole, with the added line numbers marked.
    rev = next((f for f in files if f.path == reviewed_file), None)
    after_lines = after_text.split("\n") if after_text is not None else []
    after_toks = tokens_by_line(reviewed_file, after_lines)
    rev_added_nos = {n for n, _ in rev.added} if rev else set()

    def_added = {d for f in files for lt in add_toks[f.path] for d in definitions(lt)}
    def_removed = {d for f in files for lt in rem_toks[f.path] for d in definitions(lt)}
    def_added_nontest = {d for f in files if not is_test_path(f.path) for lt in add_toks[f.path] for d in definitions(lt)}

    # Name occurrences in the after state we can see: the reviewed after file (whole), plus added and context
    # lines of every other file.
    seen: dict[str, int] = {}
    for lt in after_toks:
        for n in names(lt):
            seen[n] = seen.get(n, 0) + 1
    for f in files:
        if f.path == reviewed_file and after_text is not None:
            continue
        for lt in add_toks[f.path] + ctx_new_toks[f.path]:
            for n in names(lt):
                seen[n] = seen.get(n, 0) + 1

    # (b) definitions removed and not re-added, still referenced.
    gone = def_removed - def_added
    leftover = sum(1 for n in gone if seen.get(n, 0) > 0)
    # (c) new non-test definitions used nowhere else (only the definition itself is seen).
    new = def_added_nontest - def_removed
    unused = sum(1 for n in new if seen.get(n, 0) <= 1)
    # (d) touched files other than the reviewed file and test files.
    scope = sum(1 for f in files if f.path != reviewed_file and not is_test_path(f.path))

    # (a) duplicated windows that include added code: pool = reviewed after file (whole) + added code of other files.
    pool: dict[str, int] = {}
    added_windows: set[str] = set()

    def add_sequence(seq_tokens: list[tuple[str, bool]]):
        values = [v for v, _ in seq_tokens]
        flags = [fl for _, fl in seq_tokens]
        for i, h in enumerate(window_hashes(values)):
            pool[h] = pool.get(h, 0) + 1
            if any(flags[i:i + WINDOW]):
                added_windows.add(h)

    if after_text is not None:
        add_sequence([(v, no + 1 in rev_added_nos) for no, lt in enumerate(after_toks) for t, v in lt if significant(t, v)])
    for f in files:
        if f.path == reviewed_file and after_text is not None:
            continue
        add_sequence([(v, True) for lt in add_toks[f.path] for t, v in lt if significant(t, v)])
    dup = sum(1 for h in added_windows if pool[h] >= 2)

    # (e) Lizard decision points (cyclomatic complexity − 1, summed over functions), reviewed file before and after.
    # The −1 keeps extracting a function neutral: moving code into a new function adds no decision point.
    def ccn(text):
        if text is None:
            return 0
        return sum(fn.cyclomatic_complexity - 1 for fn in lizard.analyze_file.analyze_source_code(reviewed_file, text).function_list)

    cc_before, cc_after = ccn(before_text), ccn(after_text)
    cc = cc_after - cc_before

    return {"files": len(files), "added": added, "deleted": deleted, "dup": dup, "leftover": leftover, "unused": unused,
            "scope": scope, "cc": cc, "cc_before": cc_before, "cc_after": cc_after}


def h8(row: dict, category: str) -> int:
    """Number of worsened flags; checks matching the task's concern count twice. Lower is better."""
    doubled = CONCERN.get(category, set())
    return sum((2 if c in doubled else 1) for c in CHECKS if row[c] > 0)


def h9(row: dict) -> float | None:
    """Share of added lines over the whole patch. Lower is better."""
    total = row["added"] + row["deleted"]
    return round(row["added"] / total, 4) if total else None


def main() -> None:
    data, patches, phase = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser(), sys.argv[3]
    split = json.loads(subprocess.run(["node", str(HERE / "t1-split.mjs")], capture_output=True, text=True, check=True).stdout)
    tasks = set(split[phase])
    scored = {json.loads(l)["key"][6:] for l in open(HERE / "v6-scores.jsonl")
              if json.loads(l)["status"] == "scored" and json.loads(l)["key"].startswith("after:")}
    runs = [r for r in csv.DictReader(open(HERE / "v6-runs.csv")) if f"{r['model_id']}:{r['task_id']}" in scored and r["task_id"] in tasks]
    done = set()
    if OUT.exists():
        done = {(r["model"], r["task"]) for r in csv.DictReader(open(OUT))}
    new_file = not OUT.exists()
    with open(OUT, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for r in runs:
            key = (r["model_id"], r["task_id"])
            if key in done:
                continue
            row = {"model": key[0], "task": key[1], "phase": phase, "category": r["category"], "error": ""}
            try:
                patch = (patches / "patches" / key[0] / f"{key[1]}.patch").read_text(errors="replace")
                b = data / "before" / key[1] / r["reviewed_file"]
                a = data / "after" / key[0] / key[1] / r["reviewed_file"]
                res = run_checks(patch, r["reviewed_file"], b.read_text(errors="replace") if b.exists() else None,
                                 a.read_text(errors="replace") if a.exists() else None)
                row.update(res)
                row["h8"], row["h9"] = h8(res, r["category"]), h9(res)
            except Exception as err:  # recorded, not hidden
                row["error"] = f"{type(err).__name__}: {err}"[:200]
            w.writerow(row)
    print(f"{phase}: {len(runs)} runs, {len(tasks)} tasks")


if __name__ == "__main__":
    main()
