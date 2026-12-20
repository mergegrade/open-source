"""Small synthetic tests for the six-aids code (no network, no model calls).

  python -E -s dedup/sixaids_selftest.py
"""
import json
import os
import subprocess
import sys
import tempfile

import sixaids_lib as L
import sixaids_aids as A
import sixaids_missed as D
import sixaids_run as R
import sixaids_score as SC
import sixaids_tasks as T

FAILS = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


def sh(d, *a):
    return subprocess.run(a, cwd=d, check=True, capture_output=True, text=True).stdout


def make_repo(d):
    files = {
        "package.json": '{"name": "demo"}\n',
        "src/util/strings.ts": "export function slugifyTitle(s: string): string {\n  const t = s.trim().toLowerCase();\n"
                               "  return t.replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');\n}\n",
        "src/app/page.ts": "import { slugifyTitle } from '../util/strings.js';\n\nexport function link(t: string) {\n"
                           "  return '/p/' + slugifyTitle(t);\n}\n",
        "src/app/other.ts": "function slugifyTitle(x: string) { return x; }\nexport const y = slugifyTitle('a');\n",
        "src/util/strings.test.ts": "import { slugifyTitle } from './strings';\ntest('x', () => slugifyTitle('A B'));\n",
        "py/pkg/__init__.py": "",
        "py/pkg/helpers.py": "def normalize_name(s):\n    s = s.strip()\n    return s.lower()\n",
        "py/pkg/use.py": "from .helpers import normalize_name\n\n\ndef go(v):\n    return normalize_name(v)\n",
        "py/pyproject.toml": "[project]\nname='pkg'\n",
        "src/util/index.ts": "export { slugifyTitle } from './strings';\nexport * from './more';\n",
        "src/util/more.ts": "export function padLeftText(s: string) {\n  return ' ' + s;\n}\n",
        "src/app/nav.ts": "import { slugifyTitle, padLeftText } from '../util/index';\nexport const a = slugifyTitle('x');\n"
                          "export const b = padLeftText('y');\n",
        "py/pkg/sub/__init__.py": "from .core import tidy_label\n",
        "py/pkg/sub/core.py": "def tidy_label(s):\n    t = s.strip()\n    return t\n\n\ndef twice(s):\n    return tidy_label(tidy_label(s))\n",
        "py/pkg/user.py": "from .sub import tidy_label\n\n\ndef go(v):\n    return tidy_label(v)\n",
        "py/pkg/star/__init__.py": "from ._impl import *\n",
        "py/pkg/star/_impl.py": "__all__ = ['_hidden_join']\n\n\ndef merge_parts(a):\n    b = list(a)\n    return b\n\n\n"
                                "def _hidden_join(a):\n    b = ','.join(a)\n    return b\n\n\ndef _secret_bit(a):\n    return a\n",
        "py/pkg/staruse.py": "from .star import merge_parts, _hidden_join, _secret_bit\n\nx = merge_parts([1])\n"
                             "y = _hidden_join(['a'])\nz = _secret_bit(1)\n",
    }
    for p, t in files.items():
        os.makedirs(os.path.dirname(os.path.join(d, p)) or d, exist_ok=True)
        with open(os.path.join(d, p), "w") as fh:
            fh.write(t)
    sh(d, "git", "init", "-q")
    sh(d, "git", "add", "-A")
    sh(d, "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    return sh(d, "git", "rev-parse", "HEAD").strip()


def main():
    # task text
    body = "Add links to posts.\n\nUse `slugifyTitle(x)` from src/util/strings.ts like:\n```ts\nslugifyTitle(a)\n```\n"
    s = T.scrub("Link posts\n\n" + body, "slugifyTitle", "src/util/strings.ts")
    check("scrub removes name, path and calling code", "slugifyTitle" not in s and "strings.ts" not in s and "```" not in s)
    check("leak: file name", T.leaks("see strings.ts", "src/util/strings.ts", "src/app/page.ts") == "names_x_file")
    check("leak: call site by line", T.leaks("at page.ts:12", "src/util/strings.ts", "src/app/page.ts") == "call_site_by_line")
    check("no leak", T.leaks("Add links to posts", "src/util/strings.ts", "src/app/page.ts") is None)
    check("added imports (js)", T.added_imports("+import { a } from './x.js'\n+const b = require('../y')\n", "a.ts") == ["./x.js", "../y"])
    tasks = [{"task": f"M:r{k % 7}#{k}", "repo": f"o/r{k % 7}", "base_date": f"2026-0{1 + k % 9}-01"} for k in range(100)]
    info = T.split(tasks)
    check("split: dev >= 30 by whole repositories", info["dev"] >= 30 and len({t["repo"] for t in tasks if t["split"] == "dev"}
                                                                              & {t["repo"] for t in tasks if t["split"] == "eval"}) == 0)
    check("split is seeded", T.split([dict(t) for t in tasks]) == info)

    # similarity and parsing
    check("jaccard", abs(L.jaccard({1, 2, 3}, {2, 3, 4}) - 0.5) < 1e-9)
    check("parse: python ok/bad", L.parses("a.py", "x = 1\n") is True and L.parses("a.py", "def (:\n") is False)
    check("parse: ts ok/bad", L.parses("a.ts", "const x: number = 1;\n") is True and L.parses("a.ts", "const = ;\n") is False)
    check("parse: tsx", L.parses("a.tsx", "export const A = () => <div>x</div>;\n") is True)
    diff = "+++ b/a.ts\n@@ -1,0 +3,2 @@\n+foo(1)\n+x.bar(2)\n"
    check("added_by_file", L.added_by_file(diff) == {"a.ts": [(3, "foo(1)"), (4, "x.bar(2)")]})
    check("calls_in_lines", ("foo", None) in L.calls_in_lines(["foo(1)"]) and ("bar", "x") in L.calls_in_lines(["x.bar(2)"]))

    with tempfile.TemporaryDirectory() as d:
        base = make_repo(d)
        repo, tree = L.WorkRepo(d), None
        tree = L.WorkTree(repo)
        page = repo.show(None, "src/app/page.ts")
        check("resolve: .js import onto .ts file", L.resolves(repo, tree, "slugifyTitle", None, "src/app/page.ts", page,
                                                             "src/util/strings.ts"))
        other = repo.show(None, "src/app/other.ts")
        check("resolve: local binding is not X", not L.resolves(repo, tree, "slugifyTitle", None, "src/app/other.ts", other,
                                                               "src/util/strings.ts"))
        use = repo.show(None, "py/pkg/use.py")
        check("resolve: python relative import", L.resolves(repo, tree, "normalize_name", None, "py/pkg/use.py", use,
                                                           "py/pkg/helpers.py"))
        nav = repo.show(None, "src/app/nav.ts")
        check("resolve: one re-export hop (export {X} from)", L.resolves(repo, tree, "slugifyTitle", None, "src/app/nav.ts",
                                                                       nav, "src/util/strings.ts"))
        check("resolve: one re-export hop (export * from)", L.resolves(repo, tree, "padLeftText", None, "src/app/nav.ts",
                                                                      nav, "src/util/more.ts"))
        check("resolve: python package re-export", L.resolves(repo, tree, "tidy_label", None, "py/pkg/user.py",
                                                             repo.show(None, "py/pkg/user.py"), "py/pkg/sub/core.py"))
        check("resolve: call inside the defining file", L.resolves(repo, tree, "tidy_label", None, "py/pkg/sub/core.py",
                                                                  repo.show(None, "py/pkg/sub/core.py"), "py/pkg/sub/core.py"))
        check("resolve: re-export of another file is not X", not L.resolves(repo, tree, "padLeftText", None, "src/app/nav.ts",
                                                                           nav, "src/util/strings.ts"))
        su = repo.show(None, "py/pkg/staruse.py")
        check("resolve: python star re-export of a public name", L.resolves(repo, tree, "merge_parts", None,
                                                                           "py/pkg/staruse.py", su, "py/pkg/star/_impl.py"))
        check("resolve: python star re-export of a name in __all__", L.resolves(repo, tree, "_hidden_join", None,
                                                                               "py/pkg/staruse.py", su, "py/pkg/star/_impl.py"))
        check("resolve: python star does not re-export a private name", not L.resolves(repo, tree, "_secret_bit", None,
                                                                                       "py/pkg/staruse.py", su, "py/pkg/star/_impl.py"))
        tool = os.path.join(L.DEDUP, "mg_tools.py")
        out = subprocess.run([sys.executable, "-E", "-s", tool, "callers", "slugifyTitle"], cwd=d, capture_output=True,
                             text=True).stdout.split()
        check("mg-callers lists calls of each definition of NAME (other.ts calls its own one-line one)",
              "src/app/page.ts:4" in out and "src/app/nav.ts:2" in out and "src/app/other.ts:2" in out)
        check("mg-callers skips non-calls", not any(o.startswith("src/util/index.ts") for o in out))
        check("mg-callers prints the total", "sites:" in out)
        out2 = subprocess.run([sys.executable, "-E", "-s", tool, "callers", "tidy_label"], cwd=d, capture_output=True,
                              text=True).stdout.split()
        check("mg-callers: same file and package re-export", {"py/pkg/sub/core.py:7", "py/pkg/user.py:5"} <= set(out2))
        out = subprocess.run([sys.executable, "-E", "-s", tool, "tests", "slugifyTitle"], cwd=d, capture_output=True,
                             text=True).stdout.split()
        check("mg-tests", out == ["src/util/strings.test.ts"])

        # an agent-like change: one new caller of X and one near-copy of X; a notes file that must not count
        with open(os.path.join(d, "src/app/feed.ts"), "w") as fh:
            fh.write("import { slugifyTitle } from '../util/strings';\n\nexport function feedLink(t: string) {\n"
                     "  return '/f/' + slugifyTitle(t);\n}\n\nexport function makeSlug(v: string): string {\n"
                     "  const w = v.trim().toLowerCase();\n  return w.replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');\n}\n")
        os.makedirs(os.path.join(d, L.NOTES_DIR))
        with open(os.path.join(d, L.NOTES_DIR, "self.md"), "w") as fh:
            fh.write("- note -> x\n")
        task = {"x": "slugifyTitle", "x_def_path": "src/util/strings.ts", "x_body_lines": 3}
        R.dedup_run.GITFILES[os.path.realpath(d)] = "not a worktree"
        try:
            SC.score(d, base, task, None)
            refused = False
        except (RuntimeError, OSError):
            refused = True
        check("score refuses a tree whose .git is not the one setup left", refused)
        wt = os.path.join(d, "..", os.path.basename(d) + "-wt")
        R.dedup_run.setup({"repo_dir": d, "head": base, "set": "M"}, wt)
        for p in ("src/app/feed.ts",):
            os.replace(os.path.join(d, p), os.path.join(wt, p))
        os.rename(os.path.join(d, L.NOTES_DIR), os.path.join(wt, L.NOTES_DIR))
        r = SC.score(wt, base, task, None)
        d_main, d = d, wt
        check("score: uses_x", r["uses_x"] is True)
        check("score: near copy", r["near_copy"] is True and r["max_copy_jaccard"] >= 0.5)
        check("score: notes not in change", r["files_changed"] == ["src/app/feed.ts"])
        check("score: parse ok", r["parse_ok"] is True)
        check("score: index left clean", sh(d, "git", "diff", "--cached", "--name-only") == "")
        R.dedup_run.teardown({"repo_dir": d_main}, wt)
        d = d_main

        # B: small functions and layout
        fns = A.small_functions(type("RR", (), {"d": d, "show": lambda self, sha, p: repo.show(None, p)})(), base)
        names = {f[1] for f in fns}
        check("B: small functions, no tests", "slugifyTitle" in names and "normalize_name" in names and
              not any(p.endswith(".test.ts") for p, *_ in fns))
        desc = {(p, n, s): "does a thing" for p, n, s, *_ in fns}
        top, files = A.b_layout(fns, desc, {}, None)
        check("B: layout", "helpers/src__util.md" in top and any("-> src/util/strings.ts:slugifyTitle(" in t for t in files.values()))
        top1, files1 = A.b_layout(fns, desc, {}, 1)
        check("B: merge up one level", "helpers/src.md" in top1 and "helpers/src__util.md" not in top1)

    # D: hunks and coarse tokens
    dd = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -10,4 +10,4 @@\n ctx\n-x = 1\n-y = 2\n+x = 3\n ctx\n"
          "diff --git a/b_test.py b/b_test.py\n--- a/b_test.py\n+++ b/b_test.py\n@@ -1,3 +1,3 @@\n-a\n-b\n+c\n")
    check("D: hunks keep source with >= 3 changed lines", D.hunks(dd) == [["a.py", 10, 4, 3]])
    check("D: coarse folds names and literals", D.coarse("foo = bar(1, 'x')") == ["I", "=", "I", "(", "L", ",", "L", ")"])
    blk = "def area(w, h):\n    if w < 0 or h < 0:\n        raise ValueError('neg')\n    s = w * h\n    s = round(s, 2)\n    return s\n"
    old = "import os\n\n" + blk
    copy = "x = 1\n\n\n" + blk.replace("area", "size").replace("w", "a").replace("h", "b")
    src = old.encode()
    root = L._parser("a.py").parse(src).root_node
    win = set(range(3, 9))
    target = L.ngrams(L.parts_norm.tokens(root, src, set(), L.parts_norm.declared(root, src, win), win), D.N)
    ct = []
    for line in old.split("\n")[2:8]:
        ct += D.coarse(line)
    j, at = D.score_copy("b.py", copy, 6, target, L.ngrams(ct, D.N))
    check("D: renamed copy scores >= 0.6 at its line", j >= 0.6 and at == 4)
    check("D: message rule", bool(D.MSG.search("Fix crash")) and bool(D.MSG.search("see #12")) and not D.MSG.search("prefix"))

    # C chains, condition order, prompts
    tk = [{"task": f"t{k}", "repo": "o/a" if k < 6 else "o/b", "base_date": f"2026-01-{10 + k}"} for k in range(8)]
    ch = A.chains(tk)
    check("C: chains of >= 3, at most 5, base-date order", ch == {"o/a": ["t0", "t1", "t2", "t3", "t4"]})
    o1, o2 = R.orders(tk), R.orders(tk[:3])
    check("order: seeded, one draw per task, independent of later tasks", o1["t0"] == o2["t0"] and sorted(o1["t0"]) == sorted(R.ALL))
    t = {"prompt_task": "Do it."}
    pn, pa, pc, pf = (R.prompt_for("N", t, None), R.prompt_for("A", t, ".agent-notes/reuse.md"),
                      R.prompt_for("C", t, None), R.prompt_for("F", t, None))
    check("prompt N is task + footer", pn == "Do it.\n\n" + R.dedup_run.FOOTER)
    check("prompt A adds the fixed sentence", R.NOTE.format(file=".agent-notes/reuse.md") in pa)
    check("prompt C adds the writing line", R.C_WRITE in pc and R.NOTE.split("`")[0] not in pc)
    check("prompt F adds its sentence", R.F_TEXT in pf)
    check("F tools allowed only in F", all(x not in R.dedup_run_c.SEARCH_CMD for x in R.F_ALLOWED))
    print(json.dumps({"failed": FAILS}))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
