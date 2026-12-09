"""Rule-based variants of a Python file for V1 (see PREREGISTRATION.md): I2, I3 (invariant) and
D1-D6 (degradations). I1 (reformat) is ruff, run by variants.mjs. Each transform returns the new
text, or the input unchanged when the rule does not apply. The code is never run.

    python3 -I transforms_py.py KIND FILE   -> variant on stdout
"""
import ast
import io
import keyword
import re
import sys
import tokenize


class Text:
    """Source with conversions from ast (line, utf-8 byte column) to string offsets."""

    def __init__(self, src):
        self.src = src
        self.lines = src.splitlines(keepends=True)
        self.starts = [0]
        for line in self.lines:
            self.starts.append(self.starts[-1] + len(line))

    def offset(self, line, col_bytes):
        text = self.lines[line - 1] if line - 1 < len(self.lines) else ""
        return self.starts[line - 1] + len(text.encode("utf-8")[:col_bytes].decode("utf-8", "ignore"))

    def tok_offset(self, line, col_chars):
        return self.starts[line - 1] + col_chars


def apply_edits(src, edits):
    for start, end, value in sorted(edits, key=lambda e: -e[0]):
        src = src[:start] + value + src[end:]
    return src


def blank(s):
    return re.sub(r"[^\n]", "", s)


def node_lines(node):
    first = min([d.lineno for d in getattr(node, "decorator_list", [])] + [node.lineno])
    return first, node.end_lineno


def tokens(src):
    return list(tokenize.generate_tokens(io.StringIO(src).readline))


def name_maker(src, prefix="v"):
    n = [0]

    def make():
        while True:
            n[0] += 1
            name = f"{prefix}{n[0]}"
            if not re.search(rf"\b{name}\b", src):
                return name

    return make


FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef)


def reorder_functions(src):
    """I2: the longest run of adjacent top-level functions, in reverse order (gaps stay put)."""
    tree, t = ast.parse(src), Text(src)
    best, run = [], []
    for s in tree.body:
        run = run + [s] if isinstance(s, FUNCS) else []
        if len(run) > len(best):
            best = run
    if len(best) < 2:
        return src
    spans = [node_lines(s) for s in best]
    pieces = ["".join(t.lines[a - 1:b]) for a, b in spans]
    gaps = ["".join(t.lines[spans[i][1]:spans[i + 1][0] - 1]) for i in range(len(spans) - 1)]
    middle = pieces[::-1]
    out = middle[0] + "".join(g + p for g, p in zip(gaps, middle[1:]))
    return "".join(t.lines[:spans[0][0] - 1]) + out + "".join(t.lines[spans[-1][1]:])


def sort_imports(src):
    """I3: the leading single-line imports sorted by text (__future__ imports stay first)."""
    tree, t = ast.parse(src), Text(src)
    body = tree.body[1:] if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(getattr(tree.body[0], "value", None), ast.Constant) else tree.body
    block = []
    for s in body:
        if not isinstance(s, (ast.Import, ast.ImportFrom)) or s.lineno != s.end_lineno:
            break
        if isinstance(s, ast.ImportFrom) and s.module == "__future__":
            if block:
                break
            continue
        block.append(s)
    texts = [t.lines[s.lineno - 1] for s in block]
    ordered = sorted(texts)
    if len(block) < 2 or ordered == texts:
        return src
    lines = list(t.lines)
    for s, line in zip(block, ordered):
        lines[s.lineno - 1] = line if line.endswith("\n") else line + "\n"
    return "".join(lines)


def local_names(fn):
    args = fn.args
    names = [a.arg for a in args.posonlyargs + args.args + args.kwonlyargs + [args.vararg, args.kwarg] if a]
    declared = set()
    for n in ast.walk(fn):
        if isinstance(n, (ast.Global, ast.Nonlocal)):
            declared.update(n.names)
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            names.append(n.id)
    return [n for n in dict.fromkeys(names) if len(n) >= 4 and n not in ("self", "cls") and n not in declared]


def keyword_positions(tree):
    return {(k.lineno, k.col_offset) for k in ast.walk(tree) if isinstance(k, ast.keyword) and k.arg}


def rename_locals(src):
    """D1: locals and parameters of 4+ characters renamed to v1, v2, ... within each
    outermost function (attribute names and call keywords are left alone)."""
    tree, t = ast.parse(src), Text(src)
    toks, kw, make = tokens(src), keyword_positions(tree), name_maker(src)
    edits = {}
    outer = [n for n in ast.walk(tree) if isinstance(n, FUNCS)]
    nested = {id(c) for f in outer for c in ast.walk(f) if c is not f and isinstance(c, FUNCS)}
    for fn in (f for f in outer if id(f) not in nested):
        first, last = node_lines(fn)
        mapping = {name: make() for name in local_names(fn)}
        for i, tok in enumerate(toks):
            if tok.type != tokenize.NAME or tok.string not in mapping or not first <= tok.start[0] <= last:
                continue
            if i and toks[i - 1].string == ".":
                continue
            byte_col = len(t.lines[tok.start[0] - 1][: tok.start[1]].encode("utf-8"))
            if (tok.start[0], byte_col) in kw:
                continue
            start = t.tok_offset(*tok.start)
            edits[start] = (start, start + len(tok.string), mapping[tok.string])
    return apply_edits(src, edits.values())


def numeric(value):
    if isinstance(value, ast.UnaryOp) and isinstance(value.op, ast.USub):
        value = value.operand
    return isinstance(value, ast.Constant) and type(value.value) in (int, float)


def inline_constants(src):
    """D2: module-level UPPER_CASE numeric constants inlined at their uses, assignments blanked."""
    tree, t = ast.parse(src), Text(src)
    toks = tokens(src)
    edits = []
    for s in tree.body:
        if not (isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)):
            continue
        name = s.targets[0].id
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", name) or not numeric(s.value) or s.lineno != s.end_lineno:
            continue
        literal = ast.get_source_segment(src, s.value)
        uses = [tok for i, tok in enumerate(toks) if tok.type == tokenize.NAME and tok.string == name and tok.start[0] != s.lineno and not (i and toks[i - 1].string == ".")]
        if not uses:
            continue
        line_start = t.starts[s.lineno - 1]
        edits.append((line_start, line_start + len(t.lines[s.lineno - 1].rstrip("\n")), ""))
        edits += [(t.tok_offset(*u.start), t.tok_offset(*u.start) + len(name), f"({literal})" if literal.startswith("-") else literal) for u in uses]
    return apply_edits(src, edits)


def strip_comments(src):
    """D3: '#' comment text removed, lines kept (docstrings are strings and stay)."""
    t = Text(src)
    return apply_edits(src, [(t.tok_offset(*tok.start), t.tok_offset(*tok.end), "") for tok in tokens(src) if tok.type == tokenize.COMMENT])


def swallow_errors(src):
    """D4: every except clause becomes `except Exception:` with a `pass` body."""
    tree, t = ast.parse(src), Text(src)
    handlers = sorted((h for h in ast.walk(tree) if isinstance(h, ast.ExceptHandler)), key=lambda h: h.lineno)
    edits, covered = [], 0
    for h in handlers:
        if h.lineno <= covered:
            continue
        covered = h.end_lineno
        head = t.lines[h.lineno - 1]
        indent = head[: len(head) - len(head.lstrip())]
        body_indent = indent + "    "
        start, end = t.starts[h.lineno - 1], t.starts[h.end_lineno]
        if h.end_lineno == h.lineno:
            text = f"{indent}except Exception: pass\n"
        else:
            text = f"{indent}except Exception:\n{body_indent}pass\n" + "\n" * (h.end_lineno - h.lineno - 1)
        if end == len(t.src) and not t.src.endswith("\n"):
            text = text.removesuffix("\n")
        edits.append((start, end, text))
    return apply_edits(src, edits)


def duplicate_function(src):
    """D5: one small top-level function cloned; the second half of its call sites use the clone."""
    tree, t = ast.parse(src), Text(src)
    total = len(t.lines)
    best = None
    for s in tree.body:
        if not isinstance(s, FUNCS):
            continue
        first, last = node_lines(s)
        if last - first + 1 < 3 or last - first + 1 > total * 0.1:
            continue
        calls = sorted((c for c in ast.walk(tree) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == s.name), key=lambda c: (c.lineno, c.col_offset))
        if len(calls) >= 2 and (best is None or len(calls) > len(best[1])):
            best = (s, calls)
    if not best:
        return src
    fn, calls = best
    clone = name_maker(src, f"{fn.name}_copy")().removesuffix("1")
    first, last = node_lines(fn)
    body = "".join(t.lines[first - 1:last])
    body = re.sub(rf"\bdef\s+{fn.name}\b", f"def {clone}", body, count=1)
    end = t.starts[last]
    insert = ("" if t.src[end - 1:end] == "\n" else "\n") + "\n\n" + body
    edits = [(end, end, insert)]
    for c in calls[(len(calls) + 1) // 2:]:
        o = t.offset(c.func.lineno, c.func.col_offset)
        edits.append((o, o + len(fn.name), clone))
    return apply_edits(src, edits)


def weaken_types(src):
    """D6: parameter and return annotations removed; `x: T = v` becomes `x = v`."""
    tree, t = ast.parse(src), Text(src)
    edits = []
    for n in ast.walk(tree):
        if isinstance(n, ast.arg) and n.annotation is not None:
            start = t.offset(n.lineno, n.col_offset) + len(n.arg)
            edits.append((start, t.offset(n.annotation.end_lineno, n.annotation.end_col_offset), ""))
        if isinstance(n, FUNCS) and n.returns is not None:
            ret_start = t.offset(n.returns.lineno, n.returns.col_offset)
            arrow = t.src.rfind("->", 0, ret_start)
            while arrow > 0 and t.src[arrow - 1] in " \t":
                arrow -= 1
            edits.append((arrow, t.offset(n.returns.end_lineno, n.returns.end_col_offset), ""))
        if isinstance(n, ast.AnnAssign) and n.value is not None and isinstance(n.target, ast.Name):
            start = t.offset(n.target.end_lineno, n.target.end_col_offset)
            edits.append((start, t.offset(n.annotation.end_lineno, n.annotation.end_col_offset), " ="[:0]))
            eq = t.src.find("=", t.offset(n.annotation.end_lineno, n.annotation.end_col_offset))
            edits[-1] = (start, eq, " ")
    out = apply_edits(src, edits)
    return re.sub(r"(\S)  += ", r"\1 = ", out) if out != src else src


PY_TRANSFORMS = {
    "I2": reorder_functions,
    "I3": sort_imports,
    "D1": rename_locals,
    "D2": inline_constants,
    "D3": strip_comments,
    "D4": swallow_errors,
    "D5": duplicate_function,
    "D6": weaken_types,
}

if __name__ == "__main__":
    kind, path = sys.argv[1], sys.argv[2]
    with open(path, encoding="utf-8") as f:
        sys.stdout.write(PY_TRANSFORMS[kind](f.read()))
