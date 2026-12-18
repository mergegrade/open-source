"""Arm I of dedup/PARTS-PREREGISTRATION.md: helper bodies inlined in new code. Deterministic, no model.

Tokens come from tree-sitter leaves. Parameters become P and locally declared identifiers V; called names, member
names after `.`, other identifiers, literals, keywords and operators are kept; `return` and comments are dropped.
A helper's score is the highest Jaccard similarity of token 3-gram sets between its body and any window of one added
hunk's tokens whose length is 0.7 to 1.5 times the helper's.
"""
import math
import re
from collections import Counter, defaultdict

from slopc_functions import _KINDS, _name_js, _parser, _text, family

MAX_LINES = 15
MIN_TOKENS = 5
LO, HI = 0.7, 1.5
FLOOR = 0.15  # scores below this are not kept (no helper below it can reach the fixed threshold); X's score is always kept

_IDENT = {"identifier", "property_identifier", "field_identifier", "shorthand_property_identifier",
          "shorthand_property_identifier_pattern", "private_property_identifier", "type_identifier"}
_MEMBER = {"property_identifier", "field_identifier", "private_property_identifier"}
_ATOMIC = re.compile(r"string|template|char_literal|number|integer|float|decimal|hex|regex")
_COMMENT = re.compile(r"comment")
_DECL = {"variable_declarator": "name", "assignment": "left", "augmented_assignment": "left", "for_in_clause": "left",
         "for_statement": "left", "for_in_statement": "left", "enhanced_for_statement": "name",
         "catch_clause": "parameter", "catch_formal_parameter": "name", "with_item": "value",
         "named_expression": "name", "lambda_parameters": None, "formal_parameters": None, "parameters": None,
         "formal_parameter": "name", "required_parameter": "pattern", "optional_parameter": "pattern",
         "pattern_list": None, "tuple_pattern": None, "array_pattern": None, "object_pattern": None}


def _idents(node, src, out):
    """Identifiers under a declaring position (patterns included, member accesses and types left out)."""
    stack = [node]
    while stack:
        n = stack.pop()
        if n.type in ("identifier", "shorthand_property_identifier_pattern"):
            out.add(_text(n, src))
        elif n.type in ("attribute", "member_expression", "field_access", "subscript", "subscript_expression",
                        "type_annotation", "type"):
            continue
        else:
            stack.extend(n.children)


def declared(node, src, lines=None):
    """Names declared under `node` (optionally only by declarations that start on one of `lines`)."""
    out = set()
    stack = [node]
    while stack:
        n = stack.pop()
        stack.extend(n.children)
        if n.type in _DECL and (lines is None or n.start_point[0] + 1 in lines):
            field = _DECL[n.type]
            target = n.child_by_field_name(field) if field else n
            if target is not None:
                _idents(target, src, out)
    return out


def _called(n):
    p = n.parent
    if p is None:
        return False
    f = p.child_by_field_name("function") or (p.child_by_field_name("name") if p.type == "method_invocation" else None)
    return f is not None and f.id == n.id


def tokens(root, src, params, local, lines=None):
    """Normalised tokens of the leaves under `root` (only leaves starting on `lines` when given)."""
    out = []
    stack = [root]
    while stack:
        n = stack.pop()
        if lines is not None and (n.end_point[0] + 1 < min(lines) or n.start_point[0] + 1 > max(lines)):
            continue
        if _COMMENT.search(n.type):
            continue
        if n.child_count == 0 or (_ATOMIC.search(n.type) and n.type not in ("template_substitution",)):
            if lines is not None and n.start_point[0] + 1 not in lines:
                continue
            t = _text(n, src)
            if not t.strip() or t == "return":
                continue
            if n.type in _IDENT:
                if n.type in _MEMBER or _called(n):
                    out.append(t)
                elif t in params:
                    out.append("P")
                elif t in local:
                    out.append("V")
                else:
                    out.append(t)
            else:
                out.append(t if len(t) <= 60 else t[:60])
            continue
        stack.extend(reversed(n.children))
    return out


def grams(toks):
    return [tuple(toks[i:i + 3]) for i in range(len(toks) - 2)]


def helpers_of(path, text, wanted):
    """Normalised bodies of the functions in `wanted` ({(start, name)}) that are small enough to be helpers.
    Returns {(start, name): (eligible, tokens, body_lines)}."""
    fam, parser = family(path), _parser(path)
    if fam is None or parser is None:
        return {}
    src = text.encode("utf8", "replace")
    tree = parser.parse(src)
    out = {}
    stack = [tree.root_node]
    while stack:
        n = stack.pop()
        stack.extend(n.children)
        if n.type not in _KINDS[fam]:
            continue
        name = _name_js(n, src) if fam == "js" else (_text(n.child_by_field_name("name"), src) if n.child_by_field_name("name") else None)
        start = n.start_point[0] + 1
        if fam == "js" and n.parent is not None and n.parent.type == "variable_declarator":
            start = n.parent.start_point[0] + 1
        if (start, name) not in wanted:
            continue
        body = n.child_by_field_name("body")
        if body is None:
            continue
        plist = n.child_by_field_name("parameters") or n.child_by_field_name("parameter")
        params = set()
        if plist is not None:
            _idents(plist, src, params)
        local = declared(body, src) - params
        toks = tokens(body, src, params, local)
        blines = sum(1 for l in _text(body, src).split("\n") if l.strip() and l.strip() not in "{}()")
        out[(start, name)] = (blines <= MAX_LINES and len(toks) >= MIN_TOKENS, toks, blines)
    return out


def hunk_tokens(path, text, added_lines):
    """Normalised tokens of each run of consecutive added lines; identifiers declared in the run become V."""
    fam, parser = family(path), _parser(path)
    if fam is None or parser is None or not added_lines:
        return []
    src = text.encode("utf8", "replace")
    root = parser.parse(src).root_node
    runs, cur = [], []
    for ln in sorted(added_lines):
        if cur and ln != cur[-1] + 1:
            runs.append(cur)
            cur = []
        cur.append(ln)
    if cur:
        runs.append(cur)
    out = []
    for run in runs:
        lines = set(run)
        local = declared(root, src, lines)
        toks = tokens(root, src, set(), local, lines)
        if len(toks) >= 3:
            out.append((f"{path}:{run[0]}", toks))
    return out


def best_window(helper, hunk):
    """Highest Jaccard of 3-gram sets between helper tokens and windows of hunk tokens (0.7 to 1.5 x length)."""
    hg = set(grams(helper))
    if not hg:
        return 0.0, None
    L = len(helper)
    best, where = 0.0, None
    lo, hi = max(3, math.ceil(LO * L)), max(3, math.floor(HI * L))
    if len(hunk) < lo:
        return 0.0, None
    g = grams(hunk)
    for w in range(lo, min(hi, len(hunk)) + 1):
        n = w - 2  # grams per window
        cnt = Counter(g[:n])
        inter = sum(1 for x in cnt if x in hg)
        for i in range(0, len(g) - n + 1):
            if i:
                old, new = g[i - 1], g[i + n - 1]
                cnt[old] -= 1
                if cnt[old] == 0:
                    del cnt[old]
                    inter -= old in hg
                if cnt[new] == 0:
                    inter += new in hg
                cnt[new] += 1
            j = inter / (len(hg) + len(cnt) - inter)
            if j > best:
                best, where = j, (i, w)
    return best, where


def score_all(helpers, hunks, keep):
    """helpers: {key: tokens}; hunks: [(at, tokens)]. Scores >= FLOOR, plus every key in `keep`, with the best window."""
    hunk_grams = [set(grams(t)) for _, t in hunks]
    by_gram = defaultdict(set)
    for k, s in enumerate(hunk_grams):
        for x in s:
            by_gram[x].add(k)
    out = {}
    for key, toks in helpers.items():
        hg = set(grams(toks))
        if not hg:
            continue
        cand = set()
        for x in hg:
            cand |= by_gram.get(x, set())
        best = (0.0, None, None)
        for k in cand:
            if len(hg & hunk_grams[k]) / len(hg) < (FLOOR if key not in keep else 0):
                continue
            s, where = best_window(toks, hunks[k][1])
            if s > best[0]:
                best = (s, hunks[k][0], where)
        if best[0] >= FLOOR or key in keep:
            out[key] = best
    return out
