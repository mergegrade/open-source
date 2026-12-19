"""Recount source M with Amendment 2's filters (dedup/TASKSOURCE-PLAN.md) on run 2's 12 M repositories. No model calls.

  python -E -s tasksource_m2.py RUN2_STATE_DIR WORK_DIR OUT.csv SUMMARY.json

PRs are listed as in Amendment 1 (search API, at most 3 pages, 40 checked PRs), limited to PRs merged before run 2
started, so the same PRs are checked. For each checked PR every call that met the original M rule (exists at the
base, body at most 20 lines, defined in a file the PR does not change, not called in the calling file at the base) is
kept, then Amendment 2's rules are applied in order; a PR whose calls are all removed is counted against the rule that
removed the last of them. One clean candidate per PR (the shortest); at most 5 per repository in a capped column.
A repository is stopped after 30 minutes and recorded as timed out.
"""
import builtins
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
from slopc_functions import _KINDS, _parser, _text, family  # noqa: E402

MERGED_BEFORE = "2026-12-19T00:48:00Z"  # run 2 started 09:48 KST
REPO_SECONDS = 30 * 60
CAP = 5
RULES = ["not_source_or_fixture", "generic_short_or_builtin", "unresolved_member_call"]
FIXTURE = re.compile(r"(^|/)(fixtures?|__mocks__|mocks?|examples?)(/|$)", re.I)
GENERIC2 = set("resolve execute test error handle callback next then catch emit dispatch create build fetch start stop "
               "reset clear check validate".split())
JS_BUILTINS = set("Error TypeError RangeError SyntaxError Promise Array Object String Number Boolean Date Map Set WeakMap "
                  "WeakSet JSON Math Symbol RegExp BigInt Proxy Reflect Intl URL URLSearchParams parseInt parseFloat isNaN "
                  "isFinite setTimeout setInterval clearTimeout clearInterval setImmediate require fetch console "
                  "encodeURIComponent decodeURIComponent encodeURI decodeURI structuredClone queueMicrotask atob btoa "
                  "AbortController TextEncoder TextDecoder Buffer Event CustomEvent".split())
PY_BUILTINS = set(dir(builtins))


class Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise Timeout()


def source_or_fixture_ok(call_path, def_path):
    return ts.source_file(call_path) and ts.source_file(def_path) and not FIXTURE.search(def_path)


def name_ok(name):
    return len(name) >= ts.R_MIN_NAME and name not in ts.GENERIC and name not in GENERIC2 \
        and name not in JS_BUILTINS and name not in PY_BUILTINS


def methods_in_classes(text, path):
    """Names of methods defined inside a class in this file."""
    fam, parser = family(path), _parser(path)
    if fam is None or parser is None:
        return set()
    src = text.encode("utf8", "replace")
    out, stack = set(), [parser.parse(src).root_node]
    while stack:
        n = stack.pop()
        stack.extend(n.children)
        if n.type in _KINDS[fam]:
            p, inside = n.parent, False
            while p is not None:
                if p.type in ("class_declaration", "class_definition", "class", "class_body", "abstract_class_declaration"):
                    inside = True
                    break
                p = p.parent
            name = n.child_by_field_name("name")
            if inside and name is not None:
                out.add(_text(name, src))
    return out


def imported_modules(text, path, paths):
    """{local name: repository path} for module or namespace imports in a calling file."""
    out, here = {}, posixpath.dirname(path)
    fam = family(path)
    if fam == "js":
        pats = [r"import\s+\*\s+as\s+([\w$]+)\s+from\s+['\"]([^'\"]+)['\"]", r"import\s+([\w$]+)\s+from\s+['\"]([^'\"]+)['\"]",
                r"(?:const|let|var)\s+([\w$]+)\s*=\s*require\(\s*['\"]([^'\"]+)['\"]\s*\)"]
        for pat in pats:
            for a, mod in re.findall(pat, text):
                if not mod.startswith("."):
                    continue
                stem = posixpath.normpath(posixpath.join(here, mod))
                for ext in ("", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", "/index.ts", "/index.tsx", "/index.js"):
                    if stem + ext in paths:
                        out[a] = stem + ext
                        break
    elif fam == "py":
        for line in text.split("\n"):
            m = re.match(r"\s*import\s+([\w.]+)(?:\s+as\s+(\w+))?\s*$", line)
            if m:
                mod, a = m.group(1), m.group(2) or m.group(1).split(".")[0]
                rels = [mod.replace(".", "/")]
            else:
                m = re.match(r"\s*from\s+(\.*[\w.]*)\s+import\s+(.+)$", line)
                if not m:
                    continue
                base_mod = m.group(1)
                for part in m.group(2).strip("() ").split(","):
                    bits = part.strip().split(" as ")
                    if not bits[0].strip():
                        continue
                    a = (bits[1] if len(bits) > 1 else bits[0]).strip()
                    dots = len(base_mod) - len(base_mod.lstrip("."))
                    root = here
                    for _ in range(max(dots - 1, 0)):
                        root = posixpath.dirname(root)
                    tail = base_mod.lstrip(".").replace(".", "/")
                    sub = posixpath.join(tail, bits[0].strip()) if tail else bits[0].strip()
                    rel = posixpath.join(root, sub) if dots else sub
                    hit = next((p for p in paths if p.endswith(rel + ".py") or p.endswith(rel + "/__init__.py")), None)
                    if hit:
                        out[a] = hit
                continue
            for rel in rels:
                hit = next((p for p in paths if p.endswith(rel + ".py") or p.endswith(rel + "/__init__.py")), None)
                if hit:
                    out[a] = hit
    return out


def calls_of(code_files):
    """(name, file, status, receiver or None) for calls on added lines; receiver is the identifier before `.`."""
    defined, out = set(), []
    for f in code_files:
        for l in ts.added_lines(f.get("patch")):
            defined |= set(re.findall(rf"\b(?:def|function|class)\s+({ts.IDENT})", l))
            for mm in ts._CALL.finditer(l):
                nm = mm.group(1)
                if nm in ts._NOT_CALLS or len(nm) < 2:
                    continue
                before = l[:mm.start()].rstrip()
                recv = None
                if before.endswith("."):
                    m = re.search(rf"({ts.IDENT})\s*\??\.$", before)
                    recv = m.group(1) if m else ""
                out.append((nm, f["filename"], f.get("status"), recv))
    return defined, out


def recount_repo(gh, full, repo, log):
    checked, rows, left = 0, [], {k: 0 for k in RULES}
    any_orig = 0
    for page in range(1, 4):
        q = urllib.parse.quote(f"repo:{full} is:pr is:merged merged:2026-01-01..{MERGED_BEFORE}")
        got = gh.get(f"search/issues?q={q}&sort=created&order=desc&per_page=100&page={page}") or {}
        time.sleep(2.2)
        items = got.get("items", [])
        for it in items:
            if checked >= ts.M_PRS:
                break
            if ts.is_bot(it.get("user")):
                continue
            pr = gh.get(f"repos/{full}/pulls/{it['number']}")
            if not pr or not (pr.get("merged_at") or "").startswith("2026"):
                continue
            files = ts.pr_files(gh, full, pr["number"])
            code = [f for f in files if family(f["filename"]) and not ts.TEST.search(f["filename"])]
            added = sum(len(ts.added_lines(f.get("patch"))) for f in code)
            if not (ts.M_MIN <= added <= ts.M_MAX) or any(f.get("patch") is None and f.get("additions") for f in code):
                continue
            checked += 1
            changed = {f["filename"] for f in files} | {f.get("previous_filename") for f in files if f.get("previous_filename")}
            defined, calls = calls_of(code)
            base = pr["base"]["sha"]
            orig = []  # calls meeting the original M rule: (name, file, receiver, def_path, body)
            seen = set()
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
            stage = [c for c in orig if source_or_fixture_ok(c[1], c[3])]
            if not stage:
                left["not_source_or_fixture"] += 1
                continue
            stage = [c for c in stage if name_ok(c[0])]
            if not stage:
                left["generic_short_or_builtin"] += 1
                continue
            keep = []
            paths = None
            for nm, fpath, recv, p, b in stage:
                if recv is None:
                    keep.append((nm, fpath, recv, p, b))
                    continue
                if recv in ("this", "self"):
                    text = repo.show(base, p) or ""
                    caller_old = repo.show(base, fpath) or ""
                    # X is a method at the base in the calling file's own class hierarchy: a class method in a file
                    # the calling file imports (a base class), since the calling file's own methods are in a changed file
                    if paths is None:
                        paths = set(ts.git(repo.d, "ls-tree", "-r", "--name-only", base, check=False).split("\n"))
                    caller = caller_old + "\n" + "\n".join(ts.added_lines(next((f.get("patch") for f in code if f["filename"] == fpath), "")))
                    if nm in methods_in_classes(text, p) and p in set(imported_modules(caller, fpath, paths).values()):
                        keep.append((nm, fpath, recv, p, b))
                    continue
                if paths is None:
                    paths = set(ts.git(repo.d, "ls-tree", "-r", "--name-only", base, check=False).split("\n"))
                caller = (repo.show(base, fpath) or "") + "\n" + "\n".join(
                    ts.added_lines(next((f.get("patch") for f in code if f["filename"] == fpath), "")))
                mods = imported_modules(caller, fpath, paths)
                if mods.get(recv) == p:
                    keep.append((nm, fpath, recv, p, b))
            if not keep:
                left["unresolved_member_call"] += 1
                continue
            nm, fpath, recv, p, b = min(keep, key=lambda c: (c[4], c[0]))
            rows.append({"repo": full, "pr": pr["number"], "x": nm, "path": fpath, "x_def_path": p, "x_body_lines": b,
                         "call_form": "bare" if recv is None else ("self" if recv in ("this", "self") else "module")})
        if checked >= ts.M_PRS or len(items) < 100:
            break
    for k, r in enumerate(rows):
        r["counted_in_cap"] = int(k < CAP)
    log(f"{full}: checked {checked}, original candidates {any_orig}, clean {len(rows)}, left {left}")
    return {"repo": full, "checked": checked, "original": any_orig, "clean": len(rows), "left": left, "status": "ok"}, rows


def main():
    state, work, out_csv, out_json = sys.argv[1:5]
    signal.signal(signal.SIGALRM, _alarm)
    gh = ts.GH(print)
    t0 = time.time()
    m_repos = []
    for f in sorted(os.listdir(state)):
        if f.endswith(".json") and "__" in f:
            s = json.load(open(os.path.join(state, f)))
            if s.get("m"):
                m_repos.append((s["rank"], s["repo"]))
    summaries, rows = [], []
    for rank, full in sorted(m_repos):
        repo = ts.Repo(work, full)
        signal.alarm(REPO_SECONDS)
        try:
            s, r = recount_repo(gh, full, repo, print)
            rows += r
        except Timeout:
            s = {"repo": full, "status": "timed_out"}
            print(f"{full}: timed out after 30 minutes", flush=True)
        except SystemExit:
            raise
        except Exception as err:  # recorded per repository
            s = {"repo": full, "status": "error", "error": str(err)[:200]}
        finally:
            signal.alarm(0)
            repo.close()
        s["rank"] = rank
        summaries.append(s)
    import csv
    keys = ["repo", "pr", "x", "path", "x_def_path", "x_body_lines", "call_form", "counted_in_cap"]
    with open(out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, keys)
        w.writeheader()
        w.writerows(rows)
    json.dump({"repos": summaries, "calls": gh.calls, "hours": round((time.time() - t0) / 3600, 2)}, open(out_json, "w"), indent=1)
    print(json.dumps({"calls": gh.calls, "hours": round((time.time() - t0) / 3600, 2)}))


if __name__ == "__main__":
    main()
