"""Facts about Python files for s3-checks.mjs. Reads {"facts": {key: source}, "compare": [[key, before, after]]}
on stdin, writes JSON: per file its top-level names, imports and uses, and per pair whether the change
is only cosmetic. Nothing is executed; a file that does not parse gives null."""
import ast
import json
import sys
import warnings

warnings.simplefilter("ignore")
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def parse(source):
    try:
        return ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


def facts(source):
    tree = parse(source)
    if tree is None:
        return None
    decls, listed = [], []
    for node in tree.body:
        if isinstance(node, DEFS):
            decls.append({"name": node.name, "kind": "class" if isinstance(node, ast.ClassDef) else "function", "line": node.lineno, "start": min([node.lineno, *(d.lineno for d in node.decorator_list)]),
                          "end": node.end_lineno, "decorated": bool(node.decorator_list), "bases": [ast.unparse(b) for b in getattr(node, "bases", [])]})
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    if target.id == "__all__" and isinstance(node.value, (ast.List, ast.Tuple)):
                        listed += [e.value for e in node.value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
                    else:
                        decls.append({"name": target.id, "kind": "const", "line": node.lineno, "start": node.lineno, "end": node.end_lineno, "decorated": False, "bases": []})
    for d in decls:
        d["exported"] = d["name"] in listed or not d["name"].startswith("_")
    imports, uses = [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for a in node.names:
                imports.append({"name": a.name, "local": a.asname or a.name, "from": node.module or "", "level": node.level, "line": node.lineno})
        elif isinstance(node, ast.Import):
            for a in node.names:
                imports.append({"name": "*", "local": a.asname or a.name.split(".")[0], "from": a.name, "level": 0, "line": node.lineno})
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            uses.append([node.id, node.lineno])
        elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load):
            uses.append(["." + node.attr, node.lineno])
    return {"decls": decls, "imports": imports, "uses": uses, "listed": listed, "reexports": []}


def plain(tree):
    """The tree without docstrings and with each run of top-level imports sorted."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, *DEFS)) and node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
            node.body = node.body[1:]
    head = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    single = []
    for n in head:
        for a in n.names:
            single.append(ast.ImportFrom(n.module, [a], n.level) if isinstance(n, ast.ImportFrom) else ast.Import([a]))
    single.sort(key=ast.dump)
    tree.body = single + [n for n in tree.body if not isinstance(n, (ast.Import, ast.ImportFrom))]
    return tree


def flat(node, out):
    """The tree as a list of ('id', name) and other values, for a comparison up to a renaming."""
    if isinstance(node, ast.AST):
        out.append(type(node).__name__)
        for field, value in ast.iter_fields(node):
            if field in ("ctx", "type_comment", "kind", "type_ignores"):
                continue
            if isinstance(value, str) and field in ("id", "name", "attr", "arg", "asname"):
                out.append(("id", value))
            else:
                flat(value, out)
        out.append(")")
    elif isinstance(node, list):
        out.append("[")
        for item in node:
            flat(item, out)
        out.append("]")
    else:
        out.append(repr(node))
    return out


def renames(a, b):
    """{old: new} when b is a with names consistently renamed, else None."""
    if len(a) != len(b):
        return None
    there, back = {}, {}
    for x, y in zip(a, b):
        if isinstance(x, tuple) and isinstance(y, tuple):
            if there.setdefault(x[1], y[1]) != y[1] or back.setdefault(y[1], x[1]) != x[1]:
                return None
        elif x != y:
            return None
    return {k: v for k, v in there.items() if k != v}


def bound(tree):
    """Names the file itself gives: definitions, arguments and assigned variables, not imports."""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, DEFS):
            out.add(node.name)
        elif isinstance(node, ast.arg):
            out.add(node.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            out.add(node.id)
    return out


def compare(before, after):
    a, b = parse(before), parse(after)
    if a is None or b is None:
        return None
    found = renames(flat(plain(a), []), flat(plain(b), []))
    old, new = bound(a), bound(b)
    foreign = [[x, y] for x, y in (found or {}).items() if x not in old or y not in new]
    return {"cosmetic": found is not None, "renamed": [[x, y] for x, y in (found or {}).items()], "foreign": foreign}


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    asked = json.load(sys.stdin)

    def safe(fn, *args):
        try:
            return fn(*args)
        except RecursionError:
            return None
    json.dump({"facts": {k: safe(facts, s) for k, s in asked.get("facts", {}).items()}, "compare": {k: safe(compare, a, b) for k, a, b in asked.get("compare", [])}}, sys.stdout)
