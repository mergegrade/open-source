"""R5 run script's bridge to the cloud's definitions (r5_tasks.side_of, r5_tasks.message_of), so the
Mac's run script uses the same rules instead of a port. Prints JSON.

  python3 r5_runhelp.py files CLONE COMMIT     changed paths of COMMIT against its first parent: [{path, status, side}]
  python3 r5_runhelp.py message CLONE COMMIT   the task's commit message (r5_tasks.message_of of the commit body)
  python3 r5_runhelp.py side PATH...           side_of for each path: {path: side}
  python3 r5_runhelp.py docs CLONE REPO BASE OUT   both document versions of BASE (r5_docs.versions) under OUT/with and OUT/without
                                                 (for the smoke runs, which are not in r5-tasks.csv)
"""
import json
import subprocess
import sys

from pathlib import Path

from r5_docs import repo_quotes, versions
from r5_tasks import message_of, side_of


def git(clone, *args):
    return subprocess.run(["git", "-C", clone, *args], capture_output=True, text=True, check=True).stdout


def main():
    cmd, *rest = sys.argv[1:]
    if cmd == "files":
        clone, commit = rest
        out = []
        for line in git(clone, "diff", "--name-status", "--no-renames", f"{commit}^1", commit).splitlines():
            status, path = line.split("\t", 1)
            out.append({"path": path, "status": status[0], "side": side_of(path)})
        print(json.dumps(out))
    elif cmd == "message":
        clone, commit = rest
        print(json.dumps(message_of(git(clone, "log", "-1", "--format=%B", commit))))
    elif cmd == "side":
        print(json.dumps({p: side_of(p) for p in rest}))
    elif cmd == "docs":
        clone, repo, base, out = rest
        files, stats = versions(clone, base, repo_quotes(repo))
        for path, pair in sorted(files.items()):
            for version, text in zip(("with", "without"), pair):
                target = Path(out) / version / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
        print(json.dumps({"files": sorted(files), "documents": stats["documents"]}, default=str))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
