"""Functions and methods in one source file, for check C (SLOPC-PREREGISTRATION.md).

extract(path, text) returns one dict per function or method with at least MIN_LINES lines:
name, kind, start, end (1-based, inclusive), params_min, params_max (None = no limit), calls (sorted call
names), callable (another file can call it: exported or public), text (the function's source).
"""
import re

import tree_sitter_java
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language, Parser

MIN_LINES = 3
SOURCE = re.compile(r"\.(ts|tsx|js|jsx|mjs|cjs|py|java)$")
EXCLUDED = re.compile(
    r"(^|/)(__tests__|tests?|e2e|dist|build|out|coverage|node_modules|vendor|migrations?|venv|site-packages|__pycache__|generated|__generated__)/"
    r"|(^|/)\.[^/]+/|\.(test|spec|stories)\.[^/]+$|\.d\.ts$|\.min\.js$|(^|/)(test_[^/]*|[^/]*_test|conftest)\.py$"
    r"|(^|/)(target|generated-sources)/.*\.java$|(Test|Tests|IT)\.java$|(^|/)(package|module)-info\.java$")
STANDALONE = re.compile(
    r"(^|/)(examples?|[^/]*[-_]examples?|examples?[-_][^/]*|samples?|demos?|templates?|scripts|fixtures?|benchmarks?|[^/]*[-_]tests?)/",
    re.I)
MAX_BYTES = 512 * 1024

_LANGS = {
    "ts": Language(tree_sitter_typescript.language_typescript()),
    "tsx": Language(tree_sitter_typescript.language_tsx()),
    "js": Language(tree_sitter_javascript.language()),
    "py": Language(tree_sitter_python.language()),
    "java": Language(tree_sitter_java.language()),
}
_PARSERS = {k: Parser(v) for k, v in _LANGS.items()}


def checked(path):
    """True for a file check C indexes and checks: source, not test, generated, vendored or standalone code."""
    return bool(SOURCE.search(path)) and not EXCLUDED.search(path) and not STANDALONE.search(path)


def family(path):
    ext = path.rsplit(".", 1)[-1]
    if ext in ("ts", "tsx", "js", "jsx", "mjs", "cjs"):
        return "js"
    return {"py": "py", "java": "java"}.get(ext)


def _parser(path):
    ext = path.rsplit(".", 1)[-1]
    key = {"tsx": "tsx", "ts": "ts", "jsx": "tsx", "mjs": "js", "cjs": "js", "js": "tsx"}.get(ext, ext)
    return _PARSERS.get(key)


def _text(node, src):
    return src[node.start_byte:node.end_byte].decode("utf8", "replace")


def _name_js(node, src):
    if node.type in ("function_declaration", "generator_function_declaration", "method_definition"):
        n = node.child_by_field_name("name")
        return _text(n, src) if n else None
    parent = node.parent
    if parent is not None and parent.type == "variable_declarator":
        n = parent.child_by_field_name("name")
        return _text(n, src) if n else None
    if parent is not None and parent.type in ("pair", "public_field_definition", "field_definition"):
        n = parent.child_by_field_name("key") or parent.child_by_field_name("name") or parent.child_by_field_name("property")
        return _text(n, src) if n else None
    return None


def _exported_js(node):
    cur = node
    for _ in range(6):
        cur = cur.parent
        if cur is None:
            return False
        if cur.type == "export_statement":
            return True
        if cur.type in ("class_declaration", "class"):
            return _exported_js(cur)
    return False


def _params(node, lang, src):
    plist = node.child_by_field_name("parameters")
    if plist is None:
        p = node.child_by_field_name("parameter")
        return (1, 1) if p is not None else (0, 0)
    lo = hi = 0
    unlimited = False
    for ch in plist.named_children:
        t = ch.type
        if t in ("comment",):
            continue
        name = _text(ch, src)
        if lang == "py":
            if name in ("self", "cls"):
                continue
            if t in ("list_splat_pattern", "dictionary_splat_pattern") or name.startswith("*"):
                if name.startswith("*") and not name.startswith("**"):
                    unlimited = True
                continue
            if t in ("default_parameter", "typed_default_parameter"):
                hi += 1
                continue
        elif lang == "js":
            if t == "rest_pattern" or name.startswith("..."):
                unlimited = True
                continue
            if t == "optional_parameter" or "=" in name or re.match(r"^\w+\?", name):
                hi += 1
                continue
            if name == "this" or name.startswith("this:"):
                continue
        elif lang == "java":
            if t == "spread_parameter":
                unlimited = True
                continue
        lo += 1
        hi += 1
    return lo, (None if unlimited else hi)


_CALL = {"js": ("call_expression", "new_expression"), "py": ("call",), "java": ("method_invocation", "object_creation_expression")}


def _calls(node, lang, src):
    found = set()
    stack = [node]
    while stack:
        n = stack.pop()
        if n.type in _CALL[lang]:
            f = n.child_by_field_name("function") or n.child_by_field_name("name") or n.child_by_field_name("constructor") \
                or n.child_by_field_name("type")
            if f is not None:
                name = re.split(r"[.\s]", _text(f, src))[-1]
                name = re.sub(r"[^\w$]", "", name)
                if name:
                    found.add(name)
        stack.extend(n.children)
    return sorted(found)


_KINDS = {
    "js": {"function_declaration", "generator_function_declaration", "method_definition", "arrow_function", "function_expression", "function"},
    "py": {"function_definition"},
    "java": {"method_declaration"},
}


def _callable(node, lang, name, src):
    if lang == "js":
        return _exported_js(node)
    if lang == "py":
        return not name.startswith("_")
    mods = next((c for c in node.children if c.type == "modifiers"), None)
    return mods is not None and "public" in _text(mods, src)


def extract(path, text):
    fam = family(path)
    parser = _parser(path)
    if fam is None or parser is None:
        return []
    src = text.encode("utf8", "replace")
    tree = parser.parse(src)
    out = []
    stack = [tree.root_node]
    while stack:
        n = stack.pop()
        stack.extend(n.children)
        if n.type not in _KINDS[fam]:
            continue
        name = _name_js(n, src) if fam == "js" else (_text(n.child_by_field_name("name"), src) if n.child_by_field_name("name") else None)
        if not name:
            continue
        start, end = n.start_point[0] + 1, n.end_point[0] + 1
        if fam == "js" and n.parent is not None and n.parent.type == "variable_declarator":
            start = n.parent.start_point[0] + 1
        if end - start + 1 < MIN_LINES:
            continue
        lo, hi = _params(n, fam, src)
        out.append({"name": name, "kind": n.type, "start": start, "end": end, "params_min": lo, "params_max": hi,
                    "calls": _calls(n.child_by_field_name("body") or n, fam, src), "callable": _callable(n, fam, name, src),
                    "text": _text(n, src)})
    out.sort(key=lambda f: (f["start"], f["end"]))
    return out
