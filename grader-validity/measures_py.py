"""V5 rule-based measures for Python files: max indentation depth, short-name share, comment
line share, and the share of def parameters annotated. Reads file paths from stdin, writes one
JSON object per line.   ls work/m2/*.py | python3 -I measures_py.py
"""
import ast
import io
import json
import sys
import tokenize

SHORT_OK = {"i", "j", "k", "_", "e", "x", "y"}


def indent_depth(src):
    widths = []
    for line in src.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        widths.append(len(line.replace("\t", "    ")) - len(line.replace("\t", "    ").lstrip()))
    unit = min((w for w in widths if w > 0), default=0)
    return max(widths) // unit if unit else 0


def measures(src):
    tree = ast.parse(src)
    names = []
    params = annotated = 0
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(n.name)
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            names.append(n.id)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            a = n.args
            for arg in a.posonlyargs + a.args + a.kwonlyargs:
                if arg.arg in ("self", "cls"):
                    continue
                names.append(arg.arg)
                params += 1
                annotated += arg.annotation is not None
    comment_lines = {t.start[0] for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type == tokenize.COMMENT}
    nonblank = sum(1 for line in src.splitlines() if line.strip())
    declared = list(dict.fromkeys(names))
    short = [x for x in declared if len(x) <= 2 and x not in SHORT_OK]
    return {
        "indent": indent_depth(src),
        "shortNames": len(short) / len(declared) if declared else None,
        "comments": len(comment_lines) / nonblank if nonblank else None,
        "pyAnnotated": annotated / params if params else None,
    }


for path in sys.stdin.read().split():
    try:
        with open(path, encoding="utf-8") as f:
            out = measures(f.read())
    except (SyntaxError, ValueError, tokenize.TokenError) as err:
        out = {"error": type(err).__name__}
    print(json.dumps({"file": path.rsplit("/", 1)[-1], **out}))
