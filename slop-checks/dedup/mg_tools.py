"""Aid F's commands (dedup/SIXAIDS-PREREGISTRATION.md, "F"), run in the agent's working tree.

  mg-callers NAME   up to 50 call sites (file:line) of NAME, resolved as in TASKSOURCE-PLAN.md Amendment 3
  mg-tests NAME     test files that call NAME

A call site counts when the call resolves onto some definition of NAME in this tree: a bare call by Amendment 3
(imported by name from the defining module, or no binding of its own and a single same-package definition), a member
call by Amendment 2 rule 3 (this/self with an inherited class method, or a module imported by the calling file).
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sixaids_lib as L  # noqa: E402

MAX_CALLERS = 50


def grep(name):
    r = L.hgit(os.getcwd(), "grep", "--untracked", "-n", "-w", "-F", "-e", name, "--", ".", f":(exclude){L.NOTES_DIR}")
    for line in r.stdout.split("\n"):
        m = re.match(r"([^:]+):(\d+):(.*)$", line)
        if m:
            yield m.group(1), int(m.group(2)), m.group(3)


def resolved_sites(name, keep):
    """file:line of calls to NAME that resolve onto one of its definitions, in files `keep(path)` accepts."""
    repo = L.WorkRepo(os.getcwd())
    tree = L.WorkTree(repo)
    defs = [p for p, _ in repo.definitions(None, name, set())]
    texts, out = {}, []
    for path, ln, text in grep(name):
        if L.family(path) is None or not keep(path) or not L.ts.call_lines([text], name):
            continue
        if path not in texts:
            texts[path] = repo.show(None, path) or ""
        for nm, recv in L.calls_in_lines([text]):
            if nm == name and any(L.resolves(repo, tree, nm, recv, path, texts[path], d) for d in defs):
                out.append(f"{path}:{ln}")
                break
    return out


def callers(name):
    return resolved_sites(name, lambda p: True)


def tests(name):
    seen = []
    for site in resolved_sites(name, lambda p: bool(L.ts.TEST.search(p))):
        path = site.rsplit(":", 1)[0]
        if path not in seen:
            seen.append(path)
    return seen


def main():
    cmd = os.path.basename(sys.argv[0]) if sys.argv[0].startswith("mg-") else sys.argv.pop(1)
    if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z_$][\w$]*", sys.argv[1]):
        print("usage: mg-callers NAME | mg-tests NAME", file=sys.stderr)
        sys.exit(2)
    if cmd.endswith("callers"):
        got = callers(sys.argv[1])
        print("\n".join(got[:MAX_CALLERS]) if got else "(no call sites found)")
        print(f"(total call sites: {len(got)}{', first 50 shown' if len(got) > MAX_CALLERS else ''})")
    else:
        got = tests(sys.argv[1])
        print("\n".join(got) if got else "(no test files found)")


if __name__ == "__main__":
    main()
