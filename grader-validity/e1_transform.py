#!/usr/bin/env python3
"""E1 (E1-PREREGISTRATION.md): mechanical, form-only transforms of a Python file. No LLM.

N1 reformat (Black), N2 reorder top-level defs that module-level code does not use, S1 move the bottom
half of them to a sibling module, P1 rename locals and parameters to v1, v2, ... (positive control).
Black is pinned (uvx black==25.1.0). Needs Python 3.12 (AST positions inside f-strings).

    python3 e1_transform.py <file> <out-dir> [repo-relative path]   → variants + JSON report on stdout
    python3 e1_transform.py <file> --count                           → {"functions": n, "syntax": 0|1}
"""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

SEED = 20261212
BLACK = ["uvx", "-q", "black==25.1.0"]


def rng(seed: int):
    """mulberry32, as in e1-transform.mjs."""
    a = seed & 0xFFFFFFFF

    def nxt() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = a
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    return nxt


def permutation(n: int, seed: int = SEED) -> list[int]:
    """A seeded permutation of 0..n-1 that is never the identity (n >= 2)."""
    nxt = rng(seed)
    p = list(range(n))
    for i in range(n - 1, 0, -1):
        j = int(nxt() * (i + 1))
        p[i], p[j] = p[j], p[i]
    if p == list(range(n)):
        p = p[1:] + p[:1]
    return p


def syntax_ok(text: str) -> bool:
    try:
        ast.parse(text)
        return True
    except SyntaxError:
        return False


def top_level_functions(text: str) -> int:
    return sum(isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)) for s in ast.parse(text).body)


def public_names(text: str) -> list[str]:
    """Names a module binds at top level (defs, classes, assignments, imports), or its __all__."""
    tree = ast.parse(text)
    out: set[str] = set()
    for s in tree.body:
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(s.name)
        elif isinstance(s, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = s.targets if isinstance(s, ast.Assign) else [s.target]
            for t in targets:
                for n in ast.walk(t):
                    if isinstance(n, ast.Name):
                        out.add(n.id)
        elif isinstance(s, (ast.Import, ast.ImportFrom)):
            for a in s.names:
                if a.name != "*":
                    out.add((a.asname or a.name).split(".")[0])
    return sorted(out)


def module_level_loads(tree: ast.Module) -> set[str]:
    """Names read by code that runs at import time: everything except function bodies."""
    loads: set[str] = set()

    def visit(node: ast.AST) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in node.decorator_list:
                visit(d)
            for d in node.args.defaults + [d for d in node.args.kw_defaults if d is not None]:
                visit(d)
            if node.returns:
                visit(node.returns)
            for a in node.args.args + node.args.posonlyargs + node.args.kwonlyargs:
                if a.annotation:
                    visit(a.annotation)
            return
        if isinstance(node, ast.Lambda):
            return
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            loads.add(node.id)
        for c in ast.iter_child_nodes(node):
            visit(c)

    for s in tree.body:
        visit(s)
    return loads


def movable(text: str) -> list[dict]:
    """Top-level defs that no import-time code reads, with their decorators and the comments right above."""
    tree = ast.parse(text)
    lines = text.split("\n")
    loads = module_level_loads(tree)
    items = []
    for s in tree.body:
        if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)) or s.name in loads:
            continue
        start = min([s.lineno] + [d.lineno for d in s.decorator_list]) - 1
        while start > 0 and lines[start - 1].lstrip().startswith("#"):
            start -= 1
        items.append({"name": s.name, "start": start, "end": s.end_lineno, "node": s})
    # Keep only items whose spans do not overlap (comments shared between neighbours).
    out = []
    for it in items:
        if out and it["start"] < out[-1]["end"]:
            it["start"] = out[-1]["end"]
        out.append(it)
    return out


def replace_lines(lines: list[str], edits: list[tuple[int, int, list[str]]]) -> list[str]:
    out = list(lines)
    for start, end, new in sorted(edits, key=lambda e: -e[0]):
        out[start:end] = new
    return out


def squeeze(text: str) -> str:
    return re.sub(r"\n{4,}", "\n\n\n", text)


# ---- N1 ---------------------------------------------------------------------------------------

def black(text: str, width: int) -> str:
    proc = subprocess.run([*BLACK, "-q", "--line-length", str(width), "-"], input=text, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"black failed: {proc.stderr.strip()[:200]}")
    return proc.stdout


def n1(text: str) -> dict:
    """Black at width 120; if that leaves the file unchanged (already laid out at 120), width 80."""
    width = 120
    out = squeeze(black(text, width))
    if out == text:
        width = 80
        out = squeeze(black(text, width))
    return {"text": out, "width": width}


# ---- N2 ---------------------------------------------------------------------------------------

def n2(text: str, seed: int = SEED) -> dict:
    items = movable(text)
    if len(items) < 2:
        return {"skip": "n2_skip: fewer than 2 movable functions"}
    lines = text.split("\n")
    p = permutation(len(items), seed)
    edits = [(it["start"], it["end"], lines[items[p[i]]["start"]:items[p[i]]["end"]]) for i, it in enumerate(items)]
    return {"text": "\n".join(replace_lines(lines, edits)), "moved": len(items)}


# ---- S1 ---------------------------------------------------------------------------------------

def part_path(path: str) -> str:
    p = PurePosixPath(path)
    return str(p.with_name(f"{p.stem}_part{p.suffix}"))


def s1(path: str, text: str) -> dict:
    items = movable(text)
    if len(items) < 2:
        return {"skip": "s1_skip: fewer than 2 movable functions"}
    tree = ast.parse(text)
    lines = text.split("\n")
    moved = items[len(items) - len(items) // 2:]
    moved_names = [m["name"] for m in moved]
    stem = PurePosixPath(path).stem
    relative = any(isinstance(s, ast.ImportFrom) and s.level > 0 for s in tree.body)
    dot = "." if relative else ""
    bound = set(public_names(text)) - set(moved_names)
    imports = [s for s in tree.body if isinstance(s, (ast.Import, ast.ImportFrom))]
    imported = {(a.asname or a.name).split(".")[0] for s in imports for a in s.names}
    used: set[str] = set()
    for m in moved:
        for n in ast.walk(m["node"]):
            if isinstance(n, ast.Name) and n.id in bound and n.id not in imported:
                used.add(n.id)
    needed = sorted(used)
    # Original: drop the moved defs, import them back after the last top-level import.
    edits = [(m["start"], m["end"], []) for m in moved]
    at = imports[-1].end_lineno if imports else 0
    if not imports and tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(getattr(tree.body[0], "value", None), ast.Constant):
        at = tree.body[0].end_lineno  # after the module docstring
    edits.append((at, at, [f"from {dot}{stem}_part import {', '.join(moved_names)}"]))
    main = squeeze("\n".join(replace_lines(lines, edits)))
    # Part: the original's imports, what it needs from the original, the moved defs.
    head = ["\n".join(lines[s.lineno - 1:s.end_lineno]) for s in imports]
    if needed:
        head.append(f"from {dot}{stem} import {', '.join(needed)}")
    bodies = ["\n".join(lines[m["start"]:m["end"]]).strip("\n") for m in moved]
    part = "\n".join(head) + ("\n\n\n" if head else "") + "\n\n\n".join(bodies) + "\n"
    return {"main": main, "part": part, "part_path": part_path(path), "moved": len(moved), "added_exports": 0}


# ---- P1 ---------------------------------------------------------------------------------------

SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
COMPS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def p1(text: str) -> dict:
    tree = ast.parse(text)
    # Names that some statement binds in a way we cannot rename by position: never renamed anywhere.
    frozen: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Global, ast.Nonlocal)):
            frozen.update(n.names)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            frozen.add(n.name)
        elif isinstance(n, (ast.MatchAs, ast.MatchStar)) and n.name:
            frozen.add(n.name)
        elif isinstance(n, ast.MatchMapping) and n.rest:
            frozen.add(n.rest)
        elif isinstance(n, (ast.Import, ast.ImportFrom)) and not isinstance(n, ast.Module):
            frozen.update((a.asname or a.name).split(".")[0] for a in n.names)
    existing = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {a.arg for a in ast.walk(tree) if isinstance(a, ast.arg)}
    counter = [0]

    def fresh() -> str:
        while True:
            counter[0] += 1
            name = f"v{counter[0]}"
            if name not in existing:
                return name

    def own_bindings(scope: ast.AST) -> tuple[list[ast.arg], set[str]]:
        """Parameters and names stored directly in this scope (not in nested scopes)."""
        args: list[ast.arg] = []
        a = scope.args
        for x in a.posonlyargs + a.args + a.kwonlyargs + ([a.vararg] if a.vararg else []) + ([a.kwarg] if a.kwarg else []):
            args.append(x)
        stores: set[str] = set()

        def visit(node: ast.AST) -> None:
            for c in ast.iter_child_nodes(node):
                if isinstance(c, SCOPES + COMPS + (ast.ClassDef,)):
                    continue
                if isinstance(c, ast.Name) and isinstance(c.ctx, (ast.Store, ast.Del)):
                    stores.add(c.id)
                visit(c)

        body = scope.body if isinstance(scope.body, list) else [scope.body]
        for b in body:
            if isinstance(b, ast.Name) and isinstance(b.ctx, ast.Store):
                stores.add(b.id)
            visit(b) if not isinstance(b, SCOPES + COMPS + (ast.ClassDef,)) else None
        return args, stores

    edits: list[tuple[int, int, int, str]] = []  # (line, byte col, byte len, new)
    renamed = 0

    def walk(node: ast.AST, stack: list[dict[str, str]], in_class_first_arg: bool = False) -> None:
        nonlocal renamed
        if isinstance(node, SCOPES):
            # Decorators, defaults and annotations belong to the enclosing scope.
            if not isinstance(node, ast.Lambda):
                for d in node.decorator_list:
                    walk(d, stack)
                if node.returns:
                    walk(node.returns, stack)
            for d in node.args.defaults + [d for d in node.args.kw_defaults if d is not None]:
                walk(d, stack)
            args, stores = own_bindings(node)
            scope: dict[str, str] = {}
            for i, a in enumerate(args):
                if a.annotation:
                    walk(a.annotation, stack)
                if a.arg in frozen or (i == 0 and a.arg in ("self", "cls")):
                    continue
                scope[a.arg] = fresh()
                edits.append((a.lineno, a.col_offset, len(a.arg.encode()), scope[a.arg]))
            for s in sorted(stores):
                if s not in frozen and s not in scope:
                    scope[s] = fresh()
            renamed += len(scope)
            body = node.body if isinstance(node.body, list) else [node.body]
            for b in body:
                walk(b, stack + [scope])
            return
        if isinstance(node, ast.ClassDef):
            for d in node.decorator_list + node.bases + [k.value for k in node.keywords]:
                walk(d, stack)
            for b in node.body:
                walk(b, stack)
            return
        if isinstance(node, ast.Name):
            for sc in reversed(stack):
                if node.id in sc:
                    edits.append((node.lineno, node.col_offset, len(node.id.encode()), sc[node.id]))
                    break
            return
        for c in ast.iter_child_nodes(node):
            walk(c, stack)

    walk(tree, [])
    if not edits:
        return {"skip": "p1_skip: no locals or parameters"}
    lines = [l.encode() for l in text.split("\n")]
    for line, col, length, new in sorted(set(edits), key=lambda e: (-e[0], -e[1])):
        b = lines[line - 1]
        lines[line - 1] = b[:col] + new.encode() + b[col + length:]
    return {"text": "\n".join(l.decode() for l in lines), "renamed": renamed}


# ---- driver -----------------------------------------------------------------------------------

def transform_all(path: str, text: str) -> tuple[dict, dict]:
    report = {"path": path, "lines": len(text.split("\n")), "functions": top_level_functions(text)}
    names0 = public_names(text)
    out: dict[str, list[tuple[str, str]]] = {}
    for tid, fn in (("N1", lambda: n1(text)), ("N2", lambda: n2(text)), ("S1", lambda: s1(path, text)), ("P1", lambda: p1(text))):
        try:
            r = fn()
        except Exception as err:  # noqa: BLE001 - logged and skipped, never fixed by hand
            report[tid] = {"status": "failed", "reason": str(err).split("\n")[0][:200]}
            continue
        if "skip" in r:
            report[tid] = {"status": r["skip"].split(":")[0], "reason": r["skip"]}
            continue
        files = [(path, r["main"]), (r["part_path"], r["part"])] if "part" in r else [(path, r["text"])]
        if not all(syntax_ok(t) for _, t in files):
            report[tid] = {"status": "failed", "reason": "syntax error after transform"}
            continue
        if public_names(files[0][1]) != names0:
            report[tid] = {"status": "failed", "reason": f"public names changed: {sorted(set(names0) ^ set(public_names(files[0][1])))[:5]}"}
            continue
        if files[0][1] == text:
            report[tid] = {"status": "failed", "reason": "no change"}
            continue
        out[tid] = files
        report[tid] = {"status": "ok", **{k: r[k] for k in ("width", "moved", "renamed", "added_exports") if k in r}}
    return report, out


def main() -> None:
    file, out_dir = sys.argv[1], sys.argv[2]
    path = sys.argv[3] if len(sys.argv) > 3 else Path(file).name
    text = Path(file).read_text(encoding="utf-8")
    if out_dir == "--count":
        ok = syntax_ok(text)
        print(json.dumps({"functions": top_level_functions(text) if ok else 0, "syntax": 0 if ok else 1}))
        return
    report, out = transform_all(path, text)
    for tid, files in out.items():
        for i, (p, t) in enumerate(files):
            target = Path(out_dir) / tid / ("main" if i == 0 else "part") / p
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(t, encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
