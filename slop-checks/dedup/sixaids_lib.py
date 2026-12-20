"""Shared pieces for the six-aids study (dedup/SIXAIDS-PREREGISTRATION.md, b399da3).

Code only: no note, index, task or comment text is kept in git. Everything that holds such text is written under a
directory on the Mac given on the command line.
"""
import ast
import json
import os
import re
import subprocess
import sys
import threading
import time

DEDUP = os.path.dirname(os.path.abspath(__file__))
SLOP = os.path.dirname(DEDUP)
sys.path.insert(0, SLOP)

import parts_norm  # noqa: E402
import tasksource as ts  # noqa: E402
import tasksource_m2 as m2  # noqa: E402
import tasksource_m3 as m3  # noqa: E402
from slopc_functions import _KINDS, _name_js, _parser, _text, extract, family  # noqa: E402

SEED = 20261221
NOTES_DIR = ".agent-notes"
STOP_USD = 250.0  # list-price stop for the whole plan
DEV_COST_PER_RUN = 0.50
TS_LIB = os.environ.get("SIXAIDS_TS_LIB", "/Users/gimjian/Library/pnpm/global/5/.pnpm/typescript@5.9.3/node_modules/"
                                          "typescript/lib/typescript.js")
SYSTEM = "You are a careful code analyst. Follow the instructions exactly and output only the JSON that is asked for."
_JSON = re.compile(r"\{.*\}", re.S)


import slopc_functions as _sf  # noqa: E402


def extract_all(path, text):
    """slopc_functions.extract without its 3-line minimum: a one-line function is still a definition of its name."""
    saved = _sf.MIN_LINES
    _sf.MIN_LINES = 1
    try:
        return extract(path, text)
    finally:
        _sf.MIN_LINES = saved


# ---------------------------------------------------------------- model calls (Haiku for A and B only)

_LEDGER_LOCK = threading.Lock()


class Ledger:
    """List-price cost record (the subscription is not billed; this is the plan's stop rule)."""

    def __init__(self, path, stop=STOP_USD):
        self.path, self.stop = path, stop
        self.spent = sum(json.loads(l).get("cost") or 0 for l in open(path)) if os.path.exists(path) else 0.0

    def add(self, what, cost, secs):
        with _LEDGER_LOCK:
            self._add(what, cost, secs)

    def _add(self, what, cost, secs):
        self.spent += cost or 0
        with open(self.path, "a") as fh:
            fh.write(json.dumps({"what": what, "cost": cost, "secs": secs, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")

    def check(self):
        if self.spent >= self.stop:
            raise SystemExit(f"stop: list-price spend ${self.spent:.2f} >= ${self.stop}")


def haiku_json(prompt, ledger, what, cwd, tries=2):
    ledger.check()
    cmd = ["claude", "-p", "--model", "haiku", "--output-format", "json", "--setting-sources", "", "--strict-mcp-config",
           "--disable-slash-commands", "--tools", "", "--no-session-persistence", "--system-prompt", SYSTEM]
    for _ in range(tries):
        t0 = time.time()
        out = subprocess.run(cmd, cwd=cwd, input=prompt, capture_output=True, text=True, timeout=900)
        try:
            d = json.loads(out.stdout)
        except json.JSONDecodeError:
            d = {}
        ledger.add(what, d.get("total_cost_usd"), int(time.time() - t0))
        m = _JSON.search(d.get("result") or "")
        if m and not d.get("is_error"):
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    raise RuntimeError(f"{what}: no JSON after {tries} tries")


DESCRIBE = """For each function below, write what it does {limit}: its behaviour, what it takes and what it returns or changes, in plain words. Describe what the body does; do not repeat or rephrase the function's name.

Answer with JSON only: {{"1": "...", "2": "...", ...}}, one entry per function number.

{items}"""

DIR_SUMMARY = """Below are one-line descriptions of the small functions in one directory of a repository. Write one line, at most 20 words, saying what kinds of jobs these functions do.

Answer with JSON only: {{"summary": "..."}}

{items}"""


def describe(bodies, words, ledger, what, cwd, batch=40, workers=8):
    """{key: body} -> {key: description}; Haiku sees only the bodies. Batches run on `workers` threads."""
    from concurrent.futures import ThreadPoolExecutor
    keys, out = list(bodies), {}
    limit = f"in at most {words} words (count them; fewer is fine)" if words else "in one line"
    chunks = [keys[i:i + batch] for i in range(0, len(keys), batch)]

    def run(ci):
        chunk = chunks[ci]
        items = "\n\n".join(f"## {k}\n```\n{bodies[key][:2500]}\n```" for k, key in enumerate(chunk, 1))
        try:
            got = haiku_json(DESCRIBE.format(limit=limit, items=items), ledger, f"{what}:{ci}", cwd)
        except RuntimeError:
            return {}
        res = {}
        for k, key in enumerate(chunk, 1):
            v = got.get(str(k))
            if isinstance(v, str) and v.strip():
                res[key] = " ".join(v.split()[:words]) if words else " ".join(v.split())
        return res

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(run, range(len(chunks))):
            out.update(res)
    return out


# ---------------------------------------------------------------- normalised tokens and Jaccard

def function_tokens(path, text, start, name):
    """parts_norm tokens of one function's body (parameters -> P, locals -> V), or None."""
    got = parts_norm.helpers_of(path, text, {(start, name)})
    return got[(start, name)][1] if (start, name) in got else None


def line_tokens(path, text, lines):
    """parts_norm tokens of a set of lines of a file (identifiers declared in them -> V)."""
    fam, parser = family(path), _parser(path)
    if fam is None or parser is None or not lines:
        return []
    src = text.encode("utf8", "replace")
    root = parser.parse(src).root_node
    local = parts_norm.declared(root, src, set(lines))
    return parts_norm.tokens(root, src, set(), local, set(lines))


def ngrams(toks, n):
    return {tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a or b else 0.0


# ---------------------------------------------------------------- parse check

def parses(path, text):
    """True if the file parses: Python with ast; TypeScript and JavaScript with the TypeScript parser (TS_LIB)."""
    fam = family(path)
    if fam == "py":
        try:
            ast.parse(text)
            return True
        except (SyntaxError, ValueError):
            return False
    if fam == "js":
        kind = {"ts": "TS", "tsx": "TSX", "mts": "TS", "cts": "TS", "jsx": "JSX"}.get(path.rsplit(".", 1)[-1], "JS")
        js = ("const ts=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{"
              "const f=ts.createSourceFile(process.argv[2],s,ts.ScriptTarget.Latest,false,ts.ScriptKind[process.argv[3]]);"
              "process.stdout.write(String(f.parseDiagnostics.length))})")
        r = subprocess.run(["node", "-e", js, TS_LIB, path, kind], input=text, capture_output=True, text=True, timeout=120)
        return r.returncode == 0 and r.stdout.strip() == "0"
    return None


# ---------------------------------------------------------------- git in a tree the agent could change

HARDEN = ["-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-c", "core.attributesFile=/dev/null",
          "-c", "diff.external=", "-c", "core.pager=cat"]
GIT_ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_PAGER": "cat",
           "GIT_TERMINAL_PROMPT": "0"}
GIT_ENV.pop("GIT_EXTERNAL_DIFF", None)


def hgit(d, *args):
    """git with the repository's hooks, fsmonitor, attributes and external diff/textconv switched off."""
    args = list(args)
    if args and args[0] in ("diff", "show", "log", "grep"):
        args[1:1] = ["--no-textconv"] + (["--no-ext-diff"] if args[0] != "grep" else [])
    return subprocess.run(["git", *HARDEN, *args], cwd=d, capture_output=True, text=True, errors="replace", env=GIT_ENV)


# ---------------------------------------------------------------- Amendment 3 resolution in a working tree

class WorkRepo:
    """The Repo interface tasksource_m3.bare_rule needs, over a working tree (files as they are on disk)."""

    def __init__(self, wt):
        self.d = wt
        self._show, self._defs = {}, {}

    def files(self):
        r = hgit(self.d, "ls-files", "-co", "--exclude-standard")
        return [p for p in r.stdout.split("\n") if p and not p.startswith(NOTES_DIR + "/")]

    def show(self, _sha, path):
        if path in self._show:
            return self._show[path]
        self._show[path] = self._read(path)
        return self._show[path]

    def _read(self, path):
        try:
            with open(os.path.join(self.d, path), encoding="utf8", errors="replace") as fh:
                return fh.read()
        except OSError:
            return None

    def definitions(self, _sha, name, exclude):
        key = (name, frozenset(exclude))
        if key not in self._defs:
            self._defs[key] = self._definitions(name, exclude)
        return self._defs[key]

    def _definitions(self, name, exclude):
        r = hgit(self.d, "grep", "--untracked", "-l", "-w", "-F", "-e", name, "--", ".")
        out = []
        for path in r.stdout.split("\n"):
            if not path or path in exclude or family(path) is None or path.startswith(NOTES_DIR + "/"):
                continue
            text = self.show(None, path)
            if text is None or len(text) > 512 * 1024:
                continue
            try:
                fns = extract_all(path, text)
            except Exception:
                continue
            out += [(path, f["end"] - f["start"]) for f in fns if f["name"] == name]
        return out


class WorkTree(m3.Tree):
    def __init__(self, repo):
        self.repo, self.base = repo, None
        self.paths = set(repo.files())
        self.dirs_with_marker = set()
        for p in self.paths:
            d, f = os.path.split(p)
            if f in m3.PKG_MARKERS:
                self.dirs_with_marker.add(d)
        self._pkgs = None


_JS_REEXPORT = re.compile(r"export\s+(?:type\s+)?\{([^}]*)\}\s*from\s*['\"]([^'\"]+)['\"]", re.S)
_JS_REEXPORT_ALL = re.compile(r"export\s+\*\s+from\s*['\"]([^'\"]+)['\"]")


def reexports(repo, tree, mod_file, name, def_path):
    """True if `mod_file` re-exports `name` from `def_path` (SIXAIDS Amendment 4): Python `from .x import name`,
    JavaScript/TypeScript `export { name } from './x'` or `export * from './x'`."""
    text = repo.show(None, mod_file) or ""
    fam = family(mod_file)
    if fam == "py":
        for mod, names in m3._PY_FROM.findall(text):
            if names.strip() == "*":  # 8588656: a star import re-exports a public name, or one the source's __all__ lists
                if def_path in tree.resolve_py(mod, mod_file):
                    src = repo.show(None, def_path) or ""
                    m = re.search(r"^__all__\s*[:=][^\n]*?[\[(](.*?)[\])]", src, re.M | re.S)
                    if not name.startswith("_") or (m and re.search(rf"['\"]{re.escape(name)}['\"]", m.group(1))):
                        return True
                continue
            items = [i.strip().split(" as ") for i in names.strip("()").replace("\n", " ").split(",")]
            if any(len(i) == 1 and i[0].strip() == name or len(i) == 2 and i[0].strip() == name == i[1].strip()
                   for i in items) and def_path in tree.resolve_py(mod, mod_file):
                return True
        return False
    if fam == "js":
        specs = [spec for braces, spec in _JS_REEXPORT.findall(text)
                 if any(re.split(r"\s+as\s+", it.replace("type ", "").strip()) in ([name], [name, name])
                        for it in braces.split(","))]
        specs += _JS_REEXPORT_ALL.findall(text)
        return any(f == def_path for spec in specs for f, _ in tree.resolve_js(spec, mod_file))
    return False


def resolves(repo, tree, name, recv, caller_path, caller_text, def_path):
    """Amendment 3 (bare) or Amendment 2 rule 3 (member) resolution of one call to `name` onto `def_path`, with
    SIXAIDS Amendment 4: calls inside the defining file count (bare, or this/self to a method of it), and a bare call
    counts through one module that re-exports `name` from `def_path`."""
    if caller_path == def_path:
        return recv is None or (recv in ("this", "self") and name in m2.methods_in_classes(caller_text, caller_path))
    if recv is None:
        rule = m3.bare_rule(repo, tree, None, name, caller_path, caller_text, def_path, set())
        if rule is None:
            return True
        if rule != "unresolved_bare_call":
            return False
        for spec in m3.imported(caller_text, caller_path, name) or []:
            if family(caller_path) == "js":
                mods = [f for f, _ in tree.resolve_js(spec, caller_path) if f]
            else:
                mods = tree.resolve_py(spec, caller_path)
            if any(m != def_path and reexports(repo, tree, m, name, def_path) for m in mods):
                return True
        return False
    if recv in ("this", "self"):
        return name in m2.methods_in_classes(repo.show(None, def_path) or "", def_path) and \
            def_path in set(m2.imported_modules(caller_text, caller_path, tree.paths).values())
    return m2.imported_modules(caller_text, caller_path, tree.paths).get(recv) == def_path


def calls_in_lines(lines):
    """(name, receiver or None) of calls on these lines, as tasksource_m2.calls_of reads them."""
    out = []
    for l in lines:
        if len(l) > 5000:  # minified or generated
            continue
        for mm in ts._CALL.finditer(l):
            nm = mm.group(1)
            if nm in ts._NOT_CALLS or len(nm) < 2:
                continue
            before = l[max(0, mm.start() - 300):mm.start()].rstrip()  # a bounded tail: minified lines are huge
            recv = None
            if before.endswith("."):
                m = re.search(rf"({ts.IDENT})\s*\??\.$", before)
                recv = m.group(1) if m else ""
            out.append((nm, recv))
    return out


def added_by_file(diff):
    """{path: [(new line number, text)]} of added lines in a unified diff (-U0 or more)."""
    out, path, new = {}, None, None
    for l in diff.split("\n"):
        if l.startswith("+++ "):
            path = l[6:] if l.startswith("+++ b/") else None
            continue
        m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", l)
        if m:
            new = int(m.group(1))
            continue
        if path is None or new is None:
            continue
        if l.startswith("+"):
            out.setdefault(path, []).append((new, l[1:]))
            new += 1
        elif l.startswith("-") or l.startswith("\\"):
            continue
        else:
            new += 1
    return out
