"""Post-write reuse hint (condition H of the dedup demo, DEDUP-PREREGISTRATION.md).

After an agent has changed a working tree, list for each function it added or changed (checked source paths only)
the 5 base-commit functions with the most identifier words in common (BM25), and print a short message for the agent.
No model and no network: tree-sitter (slopc_functions) and the standard library only.

  python dedup_hint.py <repo_dir> <base_sha> [--json]
"""
import json
import math
import re
import subprocess
import sys
from collections import Counter

from reuse_lib import doc_line, signature
from slopc_functions import MAX_BYTES, checked, extract, family

TOP = 5
MAX_NEW = 15
STOP = set("self this const let var return if else for while def function true false none null undefined new await async "
           "import from export class public private static int str string void bool boolean number any in of is not and or "
           "the a to".split())


def words(text):
    out = []
    for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text):
        for part in re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", tok).replace("_", " ").lower().split():
            if len(part) > 1 and part not in STOP:
                out.append(part)
    return out


class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avg = sum(self.len) / max(len(docs), 1)
        df = Counter(w for d in self.tf for w in d)
        n = len(docs)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}
        self.k1, self.b = k1, b

    def scores(self, q):
        qc = Counter(q)
        out = []
        for tf, ln in zip(self.tf, self.len):
            s = 0.0
            for w in qc:
                f = tf.get(w)
                if f:
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * ln / self.avg))
            out.append(s)
        return out


def git(d, *args, data=None):
    return subprocess.run(["git", *args], cwd=d, input=data, capture_output=True, check=True).stdout


def base_files(d, base):
    paths = [p for p in git(d, "ls-tree", "-r", "-z", "--name-only", base).decode().split("\0") if p and checked(p) and family(p)]
    raw = git(d, "cat-file", "--batch", data=("\n".join(f"{base}:{p}" for p in paths) + "\n").encode())
    out, at = {}, 0
    for p in paths:
        nl = raw.index(b"\n", at)
        header = raw[at:nl].decode()
        at = nl + 1
        if not re.search(r" blob \d+$", header):
            continue
        size = int(header.rsplit(" ", 1)[1])
        if size <= MAX_BYTES:
            out[p] = raw[at:at + size].decode("utf8", "replace")
        at += size + 1
    return out


def added_lines(d, base):
    out, path = {}, None
    for line in git(d, "diff", "--no-color", "-U0", "-M", base, "--").decode("utf8", "replace").split("\n"):
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@") and path:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            start, n = int(m.group(1)), int(m.group(2) or 1)
            out.setdefault(path, set()).update(range(start, start + n))
    for p in git(d, "ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"):
        if p:
            out[p] = set(range(1, 10 ** 6))
    return {p: s for p, s in out.items() if checked(p) and family(p)}


def new_functions(d, base, existing=frozenset()):
    """Functions the agent added, or rewrote at least half of; an old function with a small edit is left out."""
    found = []
    for p, lines in added_lines(d, base).items():
        try:
            text = open(f"{d}/{p}", encoding="utf8", errors="replace").read()
            fns = extract(p, text)
        except Exception:  # unreadable or deleted file: nothing to hint
            continue
        for f in fns:
            touched = sum(1 for ln in range(f["start"], f["end"] + 1) if ln in lines)
            if touched and ((p, f["name"]) not in existing or touched * 2 >= f["end"] - f["start"] + 1):
                found.append({**f, "path": p})
    found.sort(key=lambda f: -(f["end"] - f["start"]))
    return found[:MAX_NEW]


def hints(d, base):
    index = []
    for p, text in base_files(d, base).items():
        try:
            fns = extract(p, text)
        except Exception:  # a file the parser cannot read is left out
            continue
        lines = text.split("\n")
        index.extend({**f, "path": p, "doc": doc_line(p, lines, f)} for f in fns)
    bm = BM25([words(f["text"]) for f in index])
    out = []
    for f in new_functions(d, base, {(g["path"], g["name"]) for g in index}):
        sc = bm.scores(words(f["text"]))
        order = sorted(range(len(index)), key=lambda i: -sc[i])
        picks = [index[i] for i in order if sc[i] > 0 and not (index[i]["path"] == f["path"] and index[i]["name"] == f["name"])][:TOP]
        out.append({"new": f"{f['path']}:{f['start']} {f['name']}",
                    "existing": [f"{g['path']}:{g['start']}  {g['name']}({signature(g)})  - {g['doc']}".rstrip(" -") for g in picks],
                    "names": [g["name"] for g in picks]})
    return out


def message(items):
    if not items:
        return ""
    parts = ["A tool compared the functions you just added or changed with the functions that already exist in this "
             "repository (by shared identifier words; many matches will not fit).", ""]
    for it in items:
        parts.append(f"Your {it['new']} - existing functions with similar words:")
        parts.extend(f"  {i}. {e}" for i, e in enumerate(it["existing"], 1))
        parts.append("")
    parts.append("If an existing function already does what part of your new code does, call it instead and remove your "
                 "copy. If none fits, leave your code as it is. Make no other changes, and keep the tests passing.")
    return "\n".join(parts)


if __name__ == "__main__":
    items = hints(sys.argv[1], sys.argv[2])
    print(json.dumps(items, indent=1) if "--json" in sys.argv else message(items))
