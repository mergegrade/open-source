"""Source M under Amendment 3 (dedup/TASKSOURCE-PLAN.md): Amendment 2's filters plus bare-call resolution, on the 50 M
repositories. No model calls.

  python -E -s -u tasksource_m3.py RUN_STATE_DIR WORK_DIR M3_STATE_DIR OUT_PREFIX [--hours 10]

RUN_STATE_DIR holds run 2's repos.json (the 50 M repositories) and per-repository states (the 11 already checked come
first, then the rest by rank). Each finished repository is saved in M3_STATE_DIR and OUT_PREFIX-m3.csv and
OUT_PREFIX-m3-repos.csv are rewritten after every repository, so interim counts exist; a rerun resumes.

Bare call `x(` (Amendment 3):
- if the calling file imports `x` by name, it counts only when the import resolves to a module of this repository
  whose file defines X at the base: a relative import, a workspace package (package.json name; the package's whole
  directory when the bare package name is imported), an `@/` alias under the package's src/ or root, or a Python
  module resolved by path; otherwise `unresolved_bare_call`;
- otherwise, if the calling file binds `x` itself (parameter, variable, destructured binding, for/with/except/lambda
  target, its own function or class `x`), it is `local_binding`;
- otherwise exactly one non-test source file in the calling file's package directory tree (nearest ancestor with
  package.json, pyproject.toml, setup.py or setup.cfg; else the repository) must define a function named X, and X there
  must not be a class method; otherwise `unresolved_bare_call`.
The calling file is read as its base text plus the PR's added lines. A PR whose candidates are all removed is counted
against the latest rule, in order, that removed one.
"""
import csv
import json
import os
import posixpath
import re
import signal
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tasksource as ts  # noqa: E402
import tasksource_m2 as m2  # noqa: E402
from slopc_functions import family  # noqa: E402

RULES = ["not_source_or_fixture", "generic_short_or_builtin", "unresolved_member_call", "local_binding",
         "unresolved_bare_call"]
PKG_MARKERS = ("package.json", "pyproject.toml", "setup.py", "setup.cfg")
JS_EXTS = ("", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", "/index.ts", "/index.tsx", "/index.js",
           "/index.jsx", "/index.mjs")


class Tree:
    """Paths and workspace packages of one base commit."""

    def __init__(self, repo, base):
        self.repo, self.base = repo, base
        self.paths = set(p for p in ts.git(repo.d, "ls-tree", "-r", "--name-only", base, check=False).split("\n") if p)
        self.dirs_with_marker = set()
        for p in self.paths:
            d, f = posixpath.split(p)
            if f in PKG_MARKERS:
                self.dirs_with_marker.add(d)
        self._pkgs = None

    def package_root(self, path):
        d = posixpath.dirname(path)
        while True:
            if d in self.dirs_with_marker:
                return d
            if not d:
                return ""
            d = posixpath.dirname(d)

    def workspace_packages(self):
        if self._pkgs is None:
            self._pkgs = {}
            for p in sorted(self.paths):
                if posixpath.basename(p) != "package.json" or "node_modules/" in p or len(self._pkgs) > 400:
                    continue
                try:
                    name = json.loads(self.repo.show(self.base, p) or "{}").get("name")
                except Exception:
                    name = None
                if name:
                    self._pkgs[name] = posixpath.dirname(p)
        return self._pkgs

    def resolve_js(self, spec, caller):
        """[(file or None, dir or None)] that `spec` imported from `caller` can name."""
        def files(stem):
            stems = [stem]
            m = re.match(r"(.*)\.(m|c)?jsx?$", stem)
            if m:  # TypeScript ESM: './x.js' names x.ts
                stems.append(m.group(1))
            return [s + e for s in stems for e in JS_EXTS if s + e in self.paths]
        if spec.startswith("."):
            return [(f, None) for f in files(posixpath.normpath(posixpath.join(posixpath.dirname(caller), spec)))]
        if spec.startswith("@/") or spec.startswith("~/"):
            root = self.package_root(caller)
            out = []
            for base in (posixpath.join(root, "src"), root):
                out += [(f, None) for f in files(posixpath.normpath(posixpath.join(base, spec[2:])))]
            return out
        pkgs = self.workspace_packages()
        for name in sorted(pkgs, key=len, reverse=True):
            if spec == name:
                return [(None, pkgs[name])]
            if spec.startswith(name + "/"):
                rest = spec[len(name) + 1:]
                d = pkgs[name]
                out = []
                for base in (d, posixpath.join(d, "src")):
                    out += [(f, None) for f in files(posixpath.normpath(posixpath.join(base, rest)))]
                return out
        # package-internal path through baseUrl or an alias such as $lib/ or #x/: resolve under the package root
        root = self.package_root(caller)
        rest = re.sub(r"^[$#~@][\w-]*/", "", spec) if re.match(r"^[$#~@][\w-]*/", spec) else spec
        out = []
        for base in (root, posixpath.join(root, "src"), posixpath.join(root, "src", "lib") if spec.startswith("$lib/") else None):
            if base is None:
                continue
            out += [(f, None) for f in files(posixpath.normpath(posixpath.join(base, rest)))]
            if spec.startswith("$lib/"):
                out += [(f, None) for f in files(posixpath.normpath(posixpath.join(base, "lib", rest)))]
        return out

    def resolve_py(self, mod, caller):
        dots = len(mod) - len(mod.lstrip("."))
        tail = mod.lstrip(".").replace(".", "/")
        if dots:
            root = posixpath.dirname(caller)
            for _ in range(dots - 1):
                root = posixpath.dirname(root)
            rel = posixpath.normpath(posixpath.join(root, tail)) if tail else root
            return [p for p in (rel + ".py", rel + "/__init__.py") if p in self.paths]
        return [p for p in self.paths if p.endswith("/" + tail + ".py") or p == tail + ".py"
                or p.endswith("/" + tail + "/__init__.py") or p == tail + "/__init__.py"]


_JS_IMPORT = re.compile(r"import\s+(?:type\s+)?(?:([\w$]+)\s*,?\s*)?(?:\*\s+as\s+[\w$]+\s*)?(?:\{([^}]*)\})?\s*from\s+"
                        r"['\"]([^'\"]+)['\"]", re.S)
_JS_REQUIRE = re.compile(r"(?:const|let|var)\s+(?:([\w$]+)|\{([^}]*)\})\s*=\s*require\(\s*['\"]([^'\"]+)['\"]\s*\)")
_PY_FROM = re.compile(r"^\s*from\s+(\.*[\w.]*)\s+import\s+(\([^)]*\)|[^\n#]+)", re.M)


def imported(text, path, name):
    """Module specifiers (JS) or module names (Python) from which `name` is imported by name; None if it is imported
    under another name (an alias is a binding that the rule cannot resolve)."""
    fam, out, aliased = family(path), [], False
    if fam == "js":
        for rx in (_JS_IMPORT, _JS_REQUIRE):
            for default, braces, spec in rx.findall(text):
                if default == name:
                    out.append(spec)
                for item in (braces or "").split(","):
                    bits = [b.strip() for b in re.split(r"\s+as\s+|:", item.replace("type ", ""))]
                    if not bits or not bits[0]:
                        continue
                    local = bits[-1]
                    if local == name:
                        if bits[0] == name:
                            out.append(spec)
                        else:
                            aliased = True
    elif fam == "py":
        for mod, names in _PY_FROM.findall(text):
            for item in names.strip("()").replace("\n", " ").split(","):
                bits = item.strip().split(" as ")
                if not bits[0].strip():
                    continue
                local = bits[-1].strip()
                if local == name:
                    if bits[0].strip() == name:
                        out.append(mod)
                    else:
                        aliased = True
    if aliased and not out:
        return None
    return out


def binds_locally(text, path, name):
    n = re.escape(name)
    w = rf"(?<![\w$.]){n}(?![\w$])"
    if family(path) == "js":
        pats = [rf"\b(?:const|let|var)\s+{n}\b", rf"\b(?:const|let|var)\s*[{{\[][^=;]*{w}[^=;]*[}}\]]\s*=",
                rf"\bfunction\s*\*?\s*[\w$]*\s*\([^)]*{w}[^)]*\)", rf"\([^()]*{w}[^()]*\)\s*(?::[^=]+)?=>",
                rf"{w}\s*=>", rf"\bcatch\s*\(\s*{n}\s*\)", rf"\b(?:function|class)\s+{n}\b",
                rf"^\s*(?:(?:public|private|protected|static|async|readonly)\s+)*{n}\s*\([^)]*\)\s*(?::[^{{]+)?\{{"]
    else:
        pats = [rf"^\s*{n}\s*(?::[^=\n]+)?=(?!=)", rf"^\s*[\w\s,()]*{w}[\w\s,()]*=(?!=)", rf"\bfor\s+[^\n:]*{w}[^\n:]*\s+in\b",
                rf"\bdef\s+\w+\s*\([^)]*{w}[^)]*\)", rf"\blambda\b[^:\n]*{w}[^:\n]*:", rf"\bas\s+{n}\b",
                rf"\b(?:def|class)\s+{n}\b", rf"\bglobal\s+[^\n]*{w}", rf"\bimport\s+{n}\b"]
    return any(re.search(p, text, re.M) for p in pats)


def bare_rule(repo, tree, base, name, caller_path, caller_text, def_path, changed):
    """None if the bare call to `name` in the caller counts with X defined in `def_path`, else the rule name."""
    specs = imported(caller_text, caller_path, name)
    if specs is None:
        return "unresolved_bare_call"
    if specs:
        for spec in specs:
            if family(caller_path) == "js":
                for f, d in tree.resolve_js(spec, caller_path):
                    if (f and f == def_path) or (d is not None and (def_path + "/").startswith(d.rstrip("/") + "/")):
                        return None
            else:
                if def_path in tree.resolve_py(spec, caller_path):
                    return None
        return "unresolved_bare_call"
    if binds_locally(caller_text, caller_path, name):
        return "local_binding"
    root = tree.package_root(caller_path)
    defs = {p for p, _ in repo.definitions(base, name, set())
            if ts.source_file(p) and not m2.FIXTURE.search(p) and (not root or (p + "/").startswith(root + "/"))}
    if defs != {def_path}:
        return "unresolved_bare_call"
    if name in m2.methods_in_classes(repo.show(base, def_path) or "", def_path):
        return "unresolved_bare_call"
    return None


def count_repo(gh, full, repo, log, merged=None, pages=3, max_checked=None, with_dates=False, known=None,
               on_checked=None):
    """Amendment 3 count for one repository. The defaults are the scan's. The six-aids notes (aid A, SIXAIDS Amendment 3)
    pass their own merged range, more pages and no checked cap, ask for merge dates, give `known` ({PR number: its
    clean rows} for PRs already checked in the m3/m4 scans, reused without fetching their files again) and
    `on_checked(checked, new_rows)`, called after each checked PR so a killed pass keeps what it found."""
    max_checked = ts.M_PRS if max_checked is None else max_checked
    checked, rows, left = 0, [], {k: 0 for k in RULES}
    any_orig = 0
    for page in range(1, pages + 1):
        q = urllib.parse.quote(f"repo:{full} is:pr is:merged merged:{merged or '2026-01-01..' + m2.MERGED_BEFORE}")
        got = gh.get(f"search/issues?q={q}&sort=created&order=desc&per_page=100&page={page}") or {}
        time.sleep(2.2)
        items = got.get("items", [])
        for it in items:
            if checked >= max_checked:
                break
            if ts.is_bot(it.get("user")):
                continue
            pr = gh.get(f"repos/{full}/pulls/{it['number']}")
            if not pr or not pr.get("merged_at") or (merged is None and not pr["merged_at"].startswith("2026")):
                continue
            if known is not None and pr["number"] in known:
                checked += 1
                new = [{**r, "merged_at": pr["merged_at"], "base": pr["base"]["sha"], "reused": 1} for r in known[pr["number"]]]
                rows += new
                if on_checked:
                    on_checked(checked, new)
                continue
            n_rows = len(rows)
            files = ts.pr_files(gh, full, pr["number"])
            code = [f for f in files if family(f["filename"]) and not ts.TEST.search(f["filename"])]
            added = sum(len(ts.added_lines(f.get("patch"))) for f in code)
            if not (ts.M_MIN <= added <= ts.M_MAX) or any(f.get("patch") is None and f.get("additions") for f in code):
                continue
            checked += 1
            if on_checked:
                on_checked(checked, [])
            changed = {f["filename"] for f in files} | {f.get("previous_filename") for f in files if f.get("previous_filename")}
            defined, calls = m2.calls_of(code)
            base = pr["base"]["sha"]
            orig, seen = [], set()
            for nm, fpath, status, recv in calls:
                if nm in defined or (nm, fpath, recv) in seen:
                    continue
                seen.add((nm, fpath, recv))
                if not repo.fetch(base):
                    break
                defs = [(p, b) for p, b in repo.definitions(base, nm, changed) if b <= ts.M_BODY]
                if not defs:
                    continue
                if status != "added":
                    old = repo.show(base, fpath)
                    if old and re.search(rf"(?<![\w$]){re.escape(nm)}\s*\(", old):
                        continue
                for p, b in defs:
                    orig.append((nm, fpath, recv, p, b))
            if not orig:
                continue
            any_orig += 1
            stage = [c for c in orig if m2.source_or_fixture_ok(c[1], c[3])]
            if not stage:
                left["not_source_or_fixture"] += 1
                continue
            stage = [c for c in stage if m2.name_ok(c[0])]
            if not stage:
                left["generic_short_or_builtin"] += 1
                continue
            tree = Tree(repo, base)
            caller_cache = {}

            def caller(fpath):
                if fpath not in caller_cache:
                    patch = next((f.get("patch") for f in code if f["filename"] == fpath), "")
                    caller_cache[fpath] = (repo.show(base, fpath) or "") + "\n" + "\n".join(ts.added_lines(patch))
                return caller_cache[fpath]

            keep, fails = [], []
            for nm, fpath, recv, p, b in stage:
                if recv is None:
                    rule = bare_rule(repo, tree, base, nm, fpath, caller(fpath), p, changed)
                elif recv in ("this", "self"):
                    ok = nm in m2.methods_in_classes(repo.show(base, p) or "", p) and \
                        p in set(m2.imported_modules(caller(fpath), fpath, tree.paths).values())
                    rule = None if ok else "unresolved_member_call"
                else:
                    rule = None if m2.imported_modules(caller(fpath), fpath, tree.paths).get(recv) == p \
                        else "unresolved_member_call"
                if rule is None:
                    keep.append((nm, fpath, recv, p, b))
                else:
                    fails.append(rule)
            if not keep:
                left[max(fails, key=RULES.index)] += 1
                continue
            nm, fpath, recv, p, b = min(keep, key=lambda c: (c[4], c[0]))
            rows.append({"repo": full, "pr": pr["number"], "x": nm, "path": fpath, "x_def_path": p, "x_body_lines": b,
                         "call_form": "bare" if recv is None else ("self" if recv in ("this", "self") else "module"),
                         **({"merged_at": pr["merged_at"], "base": base} if with_dates else {})})
            if on_checked:
                on_checked(checked, rows[n_rows:])
        if checked >= max_checked or len(items) < 100:
            break
    for k, r in enumerate(rows):
        r["counted_in_cap"] = int(k < m2.CAP)
    log(f"{full}: checked {checked}, original candidates {any_orig}, clean {len(rows)}, left {left}")
    return {"repo": full, "checked": checked, "original": any_orig, "clean": len(rows), "left": left, "status": "ok"}, rows


def write(m3_state, order, prefix):
    rows, summ = [], []
    for rank, full in order:
        f = os.path.join(m3_state, full.replace("/", "__") + ".json")
        if not os.path.exists(f):
            continue
        s = json.load(open(f))
        rows += s.pop("rows", [])
        summ.append(s)
    keys = ["repo", "pr", "x", "path", "x_def_path", "x_body_lines", "call_form", "counted_in_cap"]
    with open(prefix + "-m3.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys)
        w.writeheader()
        w.writerows(rows)
    with open(prefix + "-m3-repos.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "repo", "status", "checked", "original_candidates", "clean", "clean_capped", "api_calls",
                    "minutes"] + [f"left_{k}" for k in RULES])
        for s in summ:
            L = s.get("left", {})
            w.writerow([s["rank"], s["repo"], s["status"], s.get("checked", ""), s.get("original", ""), s.get("clean", ""),
                        s.get("clean_capped", ""), s.get("calls", ""), s.get("minutes", "")] + [L.get(k, "") for k in RULES])


def main():
    run_state, work, m3_state, prefix = sys.argv[1:5]
    hours = float(sys.argv[sys.argv.index("--hours") + 1]) if "--hours" in sys.argv else 10.0
    os.makedirs(m3_state, exist_ok=True)
    signal.signal(signal.SIGALRM, m2._alarm)
    gh = ts.GH(print)
    t0 = time.time()
    repos = json.load(open(os.path.join(run_state, "repos.json")))
    seen_before = set()
    for f in os.listdir(run_state):
        if f.endswith(".json") and "__" in f:
            s = json.load(open(os.path.join(run_state, f)))
            if s.get("m") and s.get("status") == "ok":
                seen_before.add(s["repo"])
    m_repos = [(r["rank"], r["repo"]) for r in repos if r["m"]]
    order = sorted(m_repos, key=lambda x: (x[1] not in seen_before or x[1] == "vercel/next.js", x[0]))
    for rank, full in order:
        out = os.path.join(m3_state, full.replace("/", "__") + ".json")
        if os.path.exists(out):
            continue
        if time.time() - t0 > hours * 3600:
            print(f"overall stop after {hours} hours", flush=True)
            break
        repo = ts.Repo(work, full)
        c0, r0 = gh.calls, time.time()
        signal.alarm(m2.REPO_SECONDS)
        rows, stop = [], False
        try:
            s, rows = count_repo(gh, full, repo, lambda m: print(m, flush=True))
        except m2.Timeout:
            s = {"repo": full, "status": "timed_out"}
            print(f"{full}: timed out after 30 minutes", flush=True)
        except SystemExit as e:
            s, stop = None, True
            print(f"stopped: {e}", flush=True)
        except Exception as err:
            s = {"repo": full, "status": "error", "error": str(err)[:200]}
            print(f"{full}: error {str(err)[:200]}", flush=True)
        finally:
            signal.alarm(0)
            repo.close()
        if stop:
            break
        s.update(rank=rank, calls=gh.calls - c0, minutes=round((time.time() - r0) / 60, 1), rows=rows,
                 clean_capped=sum(r["counted_in_cap"] for r in rows))
        json.dump(s, open(out, "w"))
        write(m3_state, order, prefix)
    write(m3_state, order, prefix)
    print(json.dumps({"calls": gh.calls, "hours": round((time.time() - t0) / 3600, 2)}), flush=True)


if __name__ == "__main__":
    main()
