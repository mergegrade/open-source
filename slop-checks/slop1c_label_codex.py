"""Second labeller for SLOP1C-PREREGISTRATION.md: one codex call per comment of slop1c-items.jsonl.

  python3 -I slop1c_label_codex.py slop1c-items.jsonl slop1c-labels-codex.csv [workers]

Runs `codex exec` in an empty folder (read-only sandbox, ephemeral, no user config), model from MODEL
(default gpt-5.6-terra). Resumable: comments already labelled in the output are skipped. The model sees only
the repository name, the path, the comment body and the tail of its diff hunk; never another labeller's
answer or any check output.
"""
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor

QUESTION = """You are labelling review comments that maintainers of the public GitHub repository {repo} left on \
pull requests written by AI coding agents. Read the comment and the end of the diff it was attached to, and \
classify what the maintainer is asking about.

Classes:
- existing: the maintainer says the PR re-creates code, a type or a function that already exists in the \
repository (and should use or move it).
- within_pr: the maintainer says the PR repeats the same code more than once inside its own changes.
- library: the maintainer says to use an external library or package instead.
- other: not a remark about duplicated code (a duplicated test, doc text, data or config entry; a duplicate \
check in the logic; the phrase only appears in passing; an answer to the agent).

Also say whether the comment is plainly an automated review tool posting from a user account (a tool name, \
severity badge, "Agent:" header): bot = 1, else 0.

File: {path}
Comment:
<<<
{body}
>>>
End of the diff hunk (the comment is on its last line):
<<<
{hunk}
>>>

Answer with JSON only: {{"class": "existing" | "within_pr" | "library" | "other", "bot": 0 | 1}}"""

CLASSES = {"existing", "within_pr", "library", "other"}
FIELDS = ["comment_id", "class", "bot", "model", "note"]
LOCK = threading.Lock()


def prompt(item):
    return QUESTION.format(repo=item["repo"], path=item["path"], body=item["body"], hunk=item["hunk_tail"])


def parse(text):
    m = re.search(r"\{[^{}]*\"class\"[^{}]*\}", text, re.S)
    if not m:
        return None, None
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None, None
    cls = str(obj.get("class", "")).strip().lower()
    bot = 1 if str(obj.get("bot", "0")).strip() in ("1", "true", "True") else 0
    return (cls if cls in CLASSES else None), bot


def ask(text, model):
    with tempfile.TemporaryDirectory() as empty:
        out = subprocess.run(
            ["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "--ignore-user-config",
             "-m", model, "-c", "model_reasoning_effort=medium", text],
            cwd=empty, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600,
        )
    if out.returncode:
        raise RuntimeError(out.stderr.strip().splitlines()[-1] if out.stderr.strip() else f"exit {out.returncode}")
    return out.stdout


def label(item, model, writer, out):
    cls, bot, note = None, 0, ""
    for _ in range(2):
        try:
            cls, bot = parse(ask(prompt(item), model))
        except Exception as err:  # recorded; the comment is retried on the next run
            note = f"error: {err}"[:200]
        if cls:
            break
    with LOCK:
        writer.writerow({"comment_id": item["comment_id"], "class": cls or "", "bot": bot, "model": model, "note": note})
        out.flush()
        print(item["comment_id"], cls or "-", flush=True)


def main(src, dst, workers="4"):
    model = os.environ.get("MODEL", "gpt-5.6-terra")
    done = set()
    if os.path.exists(dst):
        with open(dst, newline="") as f:
            done = {row["comment_id"] for row in csv.DictReader(f) if row["class"] in CLASSES}
    items = [json.loads(line) for line in open(src)]
    todo = [it for it in items if str(it["comment_id"]) not in done]
    new = not os.path.exists(dst)
    with open(dst, "a", newline="") as out:
        writer = csv.DictWriter(out, FIELDS)
        if new:
            writer.writeheader()
        with ThreadPoolExecutor(int(workers)) as pool:
            for it in todo:
                pool.submit(label, it, model, writer, out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
