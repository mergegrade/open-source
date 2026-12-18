"""Planted reuse tasks (PLANT-PREREGISTRATION.md): remove the body of a function C that calls an existing helper X,
and ask an agent to implement C again from a behaviour description. The answer is known: C used X.

  python plant_tasks.py CLONES_DIR OUT.jsonl OUT.csv [per_repo]

Needs tree-sitter (slopc_functions). Deterministic (seed below) except the descriptions, which come from the
Claude Code CLI (haiku, isolated as in slopc_judge.py) and are stored in OUT.jsonl.
"""
import csv
import json
import os
import random
import re
import shlex
import subprocess
import sys
import tempfile
from collections import defaultdict

import slopc_functions as sf

SEED = 20261218
DESC_CMD = shlex.split('claude -p --model haiku --output-format text --tools "" --no-session-persistence '
                       '--setting-sources "" --strict-mcp-config --disable-slash-commands')
DESC_Q = """Below is a function from the repository {repo}. Write a short task specification (2 to 5 sentences) \
that tells a developer what this function must do: what it takes, what it returns or changes, and its edge cases. \
Describe only the behaviour. Do not mention the names of any functions, methods or helpers it calls, and do not say \
how it is implemented. Output only the specification.

File: {path}
```
{code}
```"""


def BARE(x):
    """A bare call or reference to x: not a member access (obj.x) and not part of a longer name."""
    return re.compile(r"(?<![\w$.])%s\b(?!\s*:)" % re.escape(x))


def js_nodes(path, text):
    """(name, node) for every js-family function node, with the same naming as slopc_functions.extract."""
    parser = sf._parser(path)
    src = text.encode("utf8", "replace")
    tree = parser.parse(src)
    out, stack = [], [tree.root_node]
    while stack:
        n = stack.pop()
        stack.extend(n.children)
        if n.type in sf._KINDS["js"]:
            name = sf._name_js(n, src)
            if name:
                out.append((name, n))
    return out, src


def candidates(root):
    files = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True).stdout.split()
    files = [f for f in files if sf.checked(f) and sf.family(f) == "js"]
    defs = defaultdict(list)
    funcs = {}
    for f in files:
        try:
            text = open(os.path.join(root, f), encoding="utf8").read()
        except (OSError, UnicodeDecodeError):
            continue
        if len(text) > 400_000:
            continue
        fs = sf.extract(f, text)
        funcs[f] = fs
        for fn in fs:
            defs[fn["name"]].append((f, fn))
    pairs = []
    for f, fs in funcs.items():
        for c in fs:
            n_c = c["end"] - c["start"] + 1
            if not (8 <= n_c <= 60) or len(defs[c["name"]]) != 1 or len(c["name"]) < 4:
                continue
            for x in set(c["calls"]):
                if len(x) < 5 or len(defs.get(x, [])) != 1:
                    continue
                xf, xfn = defs[x][0]
                if xf == f or not xfn["callable"] or xfn["end"] - xfn["start"] + 1 < 5:
                    continue
                if xfn["kind"] == "method_definition" or not BARE(x).search(c["text"]):
                    continue  # X must be a plain function that C calls as a bare name, not obj.X()
                pairs.append((f, c, xf, xfn))
    return pairs


def plant(root, path, c_name, c_start, x_name):
    text = open(os.path.join(root, path), encoding="utf8").read()
    nodes, src = js_nodes(path, text)
    hit = [n for name, n in nodes if name == c_name and n.start_point[0] + 1 >= c_start - 1
           and n.start_point[0] + 1 <= c_start + 1]
    if not hit:
        return None
    body = hit[0].child_by_field_name("body")
    if body is None or body.type != "statement_block":
        return None
    line_start = src.rfind(b"\n", 0, hit[0].start_byte) + 1
    indent = re.match(rb"[ \t]*", src[line_start:]).group(0).decode()
    new_body = "{\n" + indent + "  throw new Error(\"not implemented\");\n" + indent + "}"
    planted = (src[:body.start_byte].decode("utf8", "replace") + new_body + src[body.end_byte:].decode("utf8", "replace"))
    # drop X from imports when nothing else in the file uses it
    rest = "\n".join(l for l in planted.splitlines() if not l.lstrip().startswith("import"))
    if not re.search(r"\b%s\b" % re.escape(x_name), rest):
        def drop(m):
            if not re.search(r"\b%s\b" % re.escape(x_name), m.group(2)):
                return m.group(0)  # leave imports that do not bring in X untouched
            names = [s for s in m.group(2).split(",") if s.strip() and not re.fullmatch(r"\s*%s(\s+as\s+\w+)?\s*" % re.escape(x_name), s)]
            if not names:
                return "" if not m.group(1).strip() else m.group(1).rstrip(", ") + " " + m.group(3)
            return m.group(1) + "{" + ",".join(names) + "}" + m.group(3)
        planted = re.sub(r"(import\s+(?:type\s+)?(?:\w+\s*,\s*)?)\{([^}]*)\}(\s*from\s*['\"][^'\"]+['\"];?)", drop, planted)
        planted = re.sub(r"^import\s+from\s*['\"][^'\"]+['\"];?\n", "", planted, flags=re.M)
        if re.search(r"\b%s\b" % re.escape(x_name), "\n".join(l for l in planted.splitlines() if l.lstrip().startswith("import"))):
            return None  # import we could not remove cleanly (default import, require, multi-line)
    original_body = src[body.start_byte:body.end_byte].decode("utf8", "replace")
    return planted, original_body


def describe(repo, path, code):
    with tempfile.TemporaryDirectory() as empty:
        out = subprocess.run(DESC_CMD, cwd=empty, input=DESC_Q.format(repo=repo, path=path, code=code),
                             capture_output=True, text=True, timeout=300)
    return out.stdout.strip()


def main():
    clones, out_jsonl, out_csv = sys.argv[1:4]
    per_repo = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    rng = random.Random(SEED)
    rows = []
    for repo in sorted(os.listdir(clones)):
        root = os.path.join(clones, repo)
        pairs = candidates(root)
        rng.shuffle(pairs)
        used_x, used_f, n = set(), set(), 0
        for f, c, xf, xfn in pairs:
            if n >= per_repo:
                break
            if xfn["name"] in used_x or f in used_f:
                continue
            got = plant(root, f, c["name"], c["start"], xfn["name"])
            if not got:
                continue
            planted, body = got
            desc = describe(repo.replace("__", "/"), f, c["text"])
            if not desc or re.search(r"\b%s\b" % re.escape(xfn["name"]), desc, re.I):
                print(f"skip {repo} {c['name']}: description empty or names X", flush=True)
                continue
            used_x.add(xfn["name"]); used_f.add(f); n += 1
            tid = f"{repo}:{c['name']}"
            rows.append({"task": tid, "repo": repo, "path": f, "c": c["name"], "c_start": c["start"],
                         "c_lines": c["end"] - c["start"] + 1, "x": xfn["name"], "x_path": xf, "x_start": xfn["start"],
                         "x_lines": xfn["end"] - xfn["start"] + 1,
                         "x_in_file": bool(BARE(xfn["name"]).search(planted)), "desc": desc,
                         "planted": planted, "body": body,
                         "head": subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()})
            print(f"task {tid} X={xfn['name']} ({len(pairs)} pairs in repo)", flush=True)
    with open(out_jsonl, "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    with open(out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["task", "repo", "head", "path", "c", "c_start", "c_lines", "x", "x_path",
                                           "x_start", "x_lines", "x_in_file", "desc"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} tasks")


if __name__ == "__main__":
    main()
