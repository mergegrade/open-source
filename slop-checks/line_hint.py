"""Line-level reuse hint (dedup/LINEHINT-PREREGISTRATION.md, stage 1).

From the lines an agent added (a -U0 diff against the base commit), find existing functions at the base that already
do what those lines do: BM25 over identifier words, called names, string literals and UPPER_CASE names, where each
existing function is described by its own body and by the code around up to 10 of its existing call sites.
No model and no network: tree-sitter (slopc_functions) and the standard library only.

  python -E -s line_hint.py <repo_dir> <base_sha> <diff_file> [--json]
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict

from dedup_hint import base_files, words
from reuse_lib import doc_line, signature
from slopc_functions import checked, extract, family

TOP = 5
MAX_QUERIES = 8
MERGE_GAP = 3
SPLIT_LINES = 40
MIN_FEATURES = 3
MAX_SITES = 10
SITE_CONTEXT = 2

_IDENT_CALL = re.compile(r"([A-Za-z_$][\w$]*)\s*\(")
_STRING = re.compile(r"""(['"`])((?:\\.|(?!\1)[^\\\n]){3,40}?)\1""")
_CONST = re.compile(r"\b[A-Z][A-Z0-9_]{3,}\b")
_NOT_CALLS = set("if for while switch catch function return typeof super elif and or not in print assert with "
                 "except lambda yield await new def class sizeof".split())


def features(text, rich=True):
    """Feature tokens of a piece of code; rich=False gives identifier words only (the ablation)."""
    out = words(text)
    if rich:
        out += ["call:" + n for n in _IDENT_CALL.findall(text) if n not in _NOT_CALLS]
        out += ["str:" + s for _, s in _STRING.findall(text)]
        out += ["const:" + c for c in _CONST.findall(text)]
    return out


class Index:
    """BM25 with postings, so a query only touches the functions that share a feature with it."""

    def __init__(self, docs, k1=1.2, b=0.75):
        self.post = defaultdict(list)
        lens = []
        for i, d in enumerate(docs):
            lens.append(len(d))
            for w, f in Counter(d).items():
                self.post[w].append((i, f))
        n = len(docs)
        self.avg = sum(lens) / max(n, 1)
        self.len = lens
        self.idf = {w: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for w, p in self.post.items()}
        self.k1, self.b = k1, b

    def scores(self, query):
        out = defaultdict(float)
        for w in set(query):
            for i, f in self.post.get(w, ()):
                out[i] += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return out


def parse_diff(diff):
    """Hunks per file: old path, old start/count, new start/count, added lines."""
    hunks, old, new, cur = [], None, None, None
    for line in diff.split("\n"):
        if line.startswith("diff --git"):
            old = new = cur = None
        elif cur is not None and line[:1] in "+-":  # inside a hunk; file headers only follow "diff --git"
            if line.startswith("+"):
                cur["added"].append(line[1:])
        elif line.startswith("--- "):
            old = line[6:] if line.startswith("--- a/") else None
        elif line.startswith("+++ "):
            new = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
            if not m or new is None:
                cur = None
                continue
            cur = {"old_path": old, "path": new, "old_start": int(m.group(1)), "old_n": int(m.group(2) or 1),
                   "new_start": int(m.group(3)), "new_n": int(m.group(4) or 1), "added": []}
            hunks.append(cur)
    return hunks


def queries(diff, rich=True):
    """Query groups from a diff: merged nearby hunks of one checked source file, big ones split by function."""
    groups = []
    for h in parse_diff(diff):
        if not (checked(h["path"]) and family(h["path"])) or not h["added"]:
            continue
        g = groups[-1] if groups else None
        if g and g["path"] == h["path"] and h["new_start"] <= g["new_end"] + MERGE_GAP + 1:
            g["added"] += h["added"]
            g["new_end"] = h["new_start"] + max(h["new_n"], 1) - 1
        else:
            groups.append({"path": h["path"], "new_start": h["new_start"], "new_end": h["new_start"] + max(h["new_n"], 1) - 1,
                           "added": list(h["added"])})
    out = []
    for g in groups:
        text = "\n".join(g["added"])
        parts = [(g["new_start"], text)]
        if len(g["added"]) > SPLIT_LINES:
            try:
                fns = extract(g["path"], text)
            except Exception:  # unparsable fragment: keep it whole
                fns = []
            if fns:
                lines, inside = g["added"], set()
                parts = []
                for f in fns:
                    parts.append((g["new_start"] + f["start"] - 1, f["text"]))
                    inside.update(range(f["start"], f["end"] + 1))
                rest = "\n".join(t for i, t in enumerate(lines, 1) if i not in inside)
                if rest.strip():
                    parts.append((g["new_start"], rest))
        for start, t in parts:
            feats = features(t, rich)
            if len(feats) >= MIN_FEATURES:
                out.append({"at": f"{g['path']}:{start}", "features": feats})
    out.sort(key=lambda q: -len(q["features"]))
    return out[:MAX_QUERIES]


def edited_functions(diff, index):
    """(path, start) of base functions that enclose an old-side position of a hunk: the code the agent was editing."""
    by_path = defaultdict(list)
    for f in index:
        by_path[f["path"]].append(f)
    out = set()
    for h in parse_diff(diff):
        if not h["old_path"]:
            continue
        if h["old_n"] > 0:
            points = range(h["old_start"], h["old_start"] + h["old_n"])
        else:
            points = [h["old_start"]]  # insertion after this line
        for f in by_path.get(h["old_path"], ()):
            if any(f["start"] <= p < f["end"] or (h["old_n"] > 0 and p == f["end"]) for p in points):
                out.add((f["path"], f["start"]))
    return out


def build_index(d, base, rich=True, sites=True):
    files = base_files(d, base)
    index, lines_of, callers = [], {}, defaultdict(list)
    for p, text in files.items():
        lines = text.split("\n")
        lines_of[p] = lines
        try:
            fns = extract(p, text)
        except Exception:  # a file the parser cannot read is left out
            continue
        index.extend({**f, "path": p, "doc": doc_line(p, lines, f)} for f in fns)
        if sites:
            for no, line in enumerate(lines, 1):
                for n in set(_IDENT_CALL.findall(line)):
                    callers[n].append((p, no))
    docs = []
    for f in index:
        own = [s for s in callers.get(f["name"], ()) if not (s[0] == f["path"] and f["start"] <= s[1] <= f["end"])]
        f["sites"] = own[:MAX_SITES]
        ctx = "\n".join("\n".join(lines_of[p][max(no - 1 - SITE_CONTEXT, 0):no + SITE_CONTEXT]) for p, no in f["sites"])
        docs.append(features(f["text"], rich) + (features(ctx, rich) if sites else []))
    return index, Index(docs)


def hints(d, base, diff, rich=True, sites=True, built=None):
    index, bm = built or build_index(d, base, rich, sites)
    skip = edited_functions(diff, index)
    out = []
    for q in queries(diff, rich):
        sc = bm.scores(q["features"])
        order = sorted((i for i in sc if sc[i] > 0 and (index[i]["path"], index[i]["start"]) not in skip),
                       key=lambda i: (-sc[i], index[i]["path"], index[i]["start"]))[:TOP]
        out.append({"at": q["at"], "picks": [{"name": index[i]["name"], "path": index[i]["path"], "start": index[i]["start"],
                                               "score": round(sc[i], 2), "signature": signature(index[i]),
                                               "doc": index[i]["doc"],
                                               "sites": [f"{p}:{n}" for p, n in index[i]["sites"][:2]]} for i in order]})
    return out


def message(items):
    items = [it for it in items if it["picks"]]
    if not items:
        return ""
    parts = ["A tool compared the lines you just added with the code that already exists in this repository (shared "
             "names, strings and called functions, including the code around places that already call each function). "
             "Many matches will not fit.", ""]
    for it in items:
        parts.append(f"Your lines at {it['at']} - existing functions that may already do part of it:")
        for k, p in enumerate(it["picks"], 1):
            used = f" (called at {', '.join(p['sites'])})" if p["sites"] else ""
            doc = f" - {p['doc']}" if p["doc"] else ""
            parts.append(f"  {k}. {p['path']}:{p['start']}  {p['name']}({p['signature']}){doc}{used}")
        parts.append("")
    parts.append("If an existing function already does what some of your added lines do, call it instead and remove "
                 "your copy. If none fits, leave your code as it is. Make no other changes, and keep the tests passing.")
    return "\n".join(parts)


if __name__ == "__main__":
    result = hints(sys.argv[1], sys.argv[2], open(sys.argv[3], encoding="utf8", errors="replace").read())
    print(json.dumps(result, indent=1) if "--json" in sys.argv else message(result))
