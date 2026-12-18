"""Mark extractor for Python files (stage 0 of the 12-18 plan).

Gives one file version's marks in the same shape as marks.mjs does for script files: every
function with its qualified name, lines and body hash, and every finding of the six rules tied
to the function it sits in. The rules and thresholds follow what MergeGrade reports for Python:
the standard library's ast (functions over 60 lines, nesting over 4, typing.cast), complexipy
(cognitive complexity over 15), ruff (F401 and F841 unused names, ANN401 `Any`, PGH003 blanket
type ignores) and the file's code lines (over 400). Rule names are the product's count names.

Needs ruff and complexipy importable by this interpreter (the product pins ruff 0.17.6 and
complexipy 9.0.0). A missing tool is an error here, never "no findings": a silent zero would
read as code without marks.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import sys

MAX_COGNITIVE = 15
MAX_FUNCTION_LINES = 60
MAX_DEPTH = 4
MAX_FILE_LINES = 400
FILE_SCOPE = "<file>"
TOP_SCOPE = "<top>"
RUFF_RULES = {"F401": "unusedVars", "F841": "unusedVars", "ANN401": "explicitAny", "PGH003": "explicitAny"}
RUFF_TIMEOUT_S = 120
NESTING = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try, ast.Match)
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCTIONS, ast.ClassDef)

Span = dict[str, object]
Mark = dict[str, object]


def code_lines(text: str) -> int:
    """Non-blank lines that are not only a comment."""
    return sum(1 for line in text.splitlines() if line.strip() and not line.strip().startswith("#"))


def body_hash(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Arguments and body without positions: equal for a function that only moved or was renamed."""
    text = ast.dump(fn.args) + "".join(ast.dump(node) for node in fn.body)
    return hashlib.sha1(text.encode()).hexdigest()[:12]


def function_spans(tree: ast.AST, scope: tuple[str, ...] = ()) -> list[Span]:
    """Every function with its name qualified by the classes and functions around it."""
    spans: list[Span] = []
    for child in ast.iter_child_nodes(tree):
        inner = scope
        if isinstance(child, SCOPES):
            inner = (*scope, child.name)
        if isinstance(child, FUNCTIONS):
            spans.append({"name": ".".join(inner), "local": child.name, "start": child.lineno, "end": child.end_lineno or child.lineno, "hash": body_hash(child), "node": child})
        spans.extend(function_spans(child, inner))
    return spans


def function_at(spans: list[Span], line: int) -> str:
    """The innermost function holding a line, or the top-level scope."""
    best: Span | None = None
    for span in spans:
        if span["start"] <= line <= span["end"] and (best is None or span["start"] >= best["start"]):
            best = span
    return str(best["name"]) if best else TOP_SCOPE


def deep_blocks(node: ast.AST, depth: int = 0) -> list[tuple[int, int]]:
    """Blocks nested deeper than MAX_DEPTH inside one function, outermost only. Inner functions
    are skipped: each is measured on its own."""
    found: list[tuple[int, int]] = []
    for child in ast.iter_child_nodes(node):
        if isinstance(child, FUNCTIONS):
            continue
        inner = depth + 1 if isinstance(child, NESTING) else depth
        if inner > MAX_DEPTH and isinstance(child, NESTING):
            found.append((child.lineno, child.end_lineno or child.lineno))
            continue
        found.extend(deep_blocks(child, inner))
    return found


def is_cast(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
    return name == "cast"


def mark(rule: str, fn: str, line: int, end: int, detail: str = "") -> Mark:
    return {"rule": rule, "fn": fn, "detail": detail, "line": line, "endLine": end}


def structure_marks(tree: ast.AST, spans: list[Span]) -> list[Mark]:
    """Long functions, deep nesting and typing.cast calls from the syntax tree."""
    marks: list[Mark] = []
    for span in spans:
        start, end = int(span["start"]), int(span["end"])
        if end - start + 1 > MAX_FUNCTION_LINES:
            marks.append(mark("longFunctions", str(span["name"]), start, end))
        marks.extend(mark("deepNesting", str(span["name"]), a, b) for a, b in deep_blocks(span["node"]))
    marks.extend(mark("explicitAny", function_at(spans, n.lineno), n.lineno, n.end_lineno or n.lineno) for n in ast.walk(tree) if is_cast(n))
    return marks


def cognitive_marks(text: str, spans: list[Span]) -> list[Mark]:
    """Functions over the cognitive complexity limit, by complexipy."""
    import complexipy

    by_start = {int(span["start"]): span for span in spans}
    marks: list[Mark] = []
    for fn in complexipy.code_complexity(text).functions:
        if fn.complexity <= MAX_COGNITIVE:
            continue
        span = by_start.get(fn.line_start)
        name = str(span["name"]) if span else function_at(spans, fn.line_start)
        marks.append(mark("cognitiveViolations", name, fn.line_start, fn.line_end))
    return marks


def run_ruff(text: str) -> list[dict]:
    """ruff's findings for the four rules, with the project's own settings ignored."""
    cmd = [sys.executable, "-m", "ruff", "check", "--isolated", "--no-cache", "--exit-zero", "--output-format", "json", "--select", ",".join(RUFF_RULES), "--stdin-filename", "file.py", "-"]
    done = subprocess.run(cmd, input=text, capture_output=True, text=True, timeout=RUFF_TIMEOUT_S, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"ruff failed: {done.stderr.strip()[:200]}")
    return json.loads(done.stdout or "[]")


def ruff_marks(findings: list[dict], spans: list[Span]) -> list[Mark]:
    marks: list[Mark] = []
    for finding in findings:
        rule = RUFF_RULES.get(finding.get("code"))
        if rule is None:
            continue
        line = finding["location"]["row"]
        end = finding.get("end_location", {}).get("row", line)
        named = re.search(r"`([^`]+)`", finding.get("message", "")) if rule == "unusedVars" else None
        marks.append(mark(rule, function_at(spans, line), line, end, named.group(1) if named else ""))
    return marks


def marks_of(text: str, ruff=run_ruff) -> dict:
    """One file version's functions and marks; a file that does not parse has none and says so."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return {"parseError": True, "functions": [], "marks": []}
    spans = function_spans(tree)
    marks = structure_marks(tree, spans) + cognitive_marks(text, spans) + ruff_marks(ruff(text), spans)
    if code_lines(text) > MAX_FILE_LINES:
        marks.append(mark("longFiles", FILE_SCOPE, 1, 1))
    functions = [{key: span[key] for key in ("name", "local", "start", "end", "hash")} for span in spans]
    return {"parseError": False, "functions": functions, "marks": sorted(marks, key=lambda m: (m["line"], m["rule"]))}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8", errors="replace") as handle:
        print(json.dumps(marks_of(handle.read())))
