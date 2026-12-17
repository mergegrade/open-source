"""Helpers for the reuse list experiment (REUSE-PREREGISTRATION.md): call names on given lines, and the signature and
first doc line of a function. Text helpers are in reuse_text.py."""
import re

from slopc_functions import _CALL, _parser, _text, family


def calls_on_lines(path, text, lines):
    """Call names (last segment, as slopc_functions._calls) of calls whose first line is in `lines`."""
    fam, parser = family(path), _parser(path)
    if fam is None or parser is None or not lines:
        return set()
    src = text.encode("utf8", "replace")
    found, stack = set(), [parser.parse(src).root_node]
    while stack:
        n = stack.pop()
        stack.extend(n.children)
        if n.type not in _CALL[fam] or n.start_point[0] + 1 not in lines:
            continue
        f = n.child_by_field_name("function") or n.child_by_field_name("name") or n.child_by_field_name("constructor") \
            or n.child_by_field_name("type")
        if f is None:
            continue
        name = re.sub(r"[^\w$]", "", re.split(r"[.\s]", _text(f, src))[-1])
        if name:
            found.add(name)
    return found


def signature(fn):
    """The parameter list of a function as written, whitespace collapsed, at most 120 characters."""
    text = fn["text"]
    at = text.find(fn["name"])
    at = at + len(fn["name"]) if at >= 0 else 0
    open_ = text.find("(", at)
    arrow = text.find("=>", at)
    if open_ < 0 or (0 <= arrow < open_):
        head = text[at:arrow if arrow >= 0 else at].strip(" =:")
        params = re.sub(r"^(async\s+)", "", head)
    else:
        depth, end = 0, open_
        for end in range(open_, len(text)):
            depth += {"(": 1, ")": -1}.get(text[end], 0)
            if depth == 0:
                break
        params = text[open_ + 1:end]
    params = re.sub(r"\s+", " ", params).strip()
    return params if len(params) <= 120 else params[:117] + "..."


_DOC_PY = re.compile(r':[ \t]*(?:#[^\n]*)?\n\s*[rRbBuU]?("""|\'\'\'|"|\')\s*(.*?)\s*(?:\1|\n)', re.S)


def doc_line(path, file_lines, fn):
    """First line of the function's doc comment (docstring in Python, the comment block just above elsewhere)."""
    if family(path) == "py":
        colon = re.search(r":[ \t]*(?:#[^\n]*)?\n", fn["text"])
        m = _DOC_PY.match(fn["text"], colon.start()) if colon else None
        return m.group(2).split("\n")[0].strip()[:100] if m else ""
    i = fn["start"] - 2
    while i >= 0 and (not file_lines[i].strip() or file_lines[i].strip().startswith("@")):
        i -= 1
    if i < 0:
        return ""
    last = file_lines[i].strip()
    if last.startswith("//"):
        j = i
        while j - 1 >= 0 and file_lines[j - 1].strip().startswith("//"):
            j -= 1
        return file_lines[j].strip().lstrip("/").strip()[:100]
    if not last.endswith("*/"):
        return ""
    j = i
    while j >= 0 and "/*" not in file_lines[j]:
        j -= 1
    for line in file_lines[max(j, 0):i + 1]:
        t = re.sub(r"^\s*(/\*\*?|\*/?|\*)", "", line).replace("*/", "").strip()
        if t and not t.startswith("@"):
            return t[:100]
    return ""
