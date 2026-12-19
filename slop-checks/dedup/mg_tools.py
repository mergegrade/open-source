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
    r = subprocess.run(["git", "grep", "--untracked", "-n", "-w", "-F", "-e", name, "--", ".", f":(exclude){L.NOTES_DIR}"],
                       capture_output=True, text=True)
    for line in r.stdout.split("\n"):
        m = re.match(r"([^:]+):(\d+):(.*)$", line)
        if m:
            yield m.group(1), int(m.group(2)), m.group(3)


def callers(name):
    repo = L.WorkRepo(os.getcwd())
    tree = L.WorkTree(repo)
    defs = [p for p, _ in repo.definitions(None, name, set())]
    texts, out = {}, []
    for path, ln, text in grep(name):
        if L.family(path) is None or not L.ts.call_lines([text], name):
            continue
        if path not in texts:
            texts[path] = repo.show(None, path) or ""
        for nm, recv in L.calls_in_lines([text]):
            if nm == name and any(L.resolves(repo, tree, nm, recv, path, texts[path], d) for d in defs):
                out.append(f"{path}:{ln}")
                break
        if len(out) >= MAX_CALLERS:
            break
    return out


def tests(name):
    pat = re.compile(rf"(?<![\w$]){re.escape(name)}\s*\(")
    seen = []
    for path, _ln, text in grep(name):
        if L.ts.TEST.search(path) and pat.search(text) and path not in seen:
            seen.append(path)
    return seen


def main():
    cmd = os.path.basename(sys.argv[0]) if sys.argv[0].startswith("mg-") else sys.argv.pop(1)
    if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z_$][\w$]*", sys.argv[1]):
        print("usage: mg-callers NAME | mg-tests NAME", file=sys.stderr)
        sys.exit(2)
    got = callers(sys.argv[1]) if cmd.endswith("callers") else tests(sys.argv[1])
    print("\n".join(got) if got else f"(no {'call sites' if cmd.endswith('callers') else 'test files'} found)")


if __name__ == "__main__":
    main()
