"""Second labeller for step 0 of SLOPC-PREREGISTRATION.md: the kind of each agreed `existing` comment of check 1c.

  python3 -I slopc_kind_codex.py slop1c-items.jsonl slop1c-labels-agreed.csv slopc-kinds-codex.csv [workers]

Labels only the comments whose agreed class (both 1c labellers) is `existing` and that are not bot comments.
Runs `codex exec` in an empty folder (read-only sandbox, ephemeral, no user config), model from MODEL (default
gpt-5.6-terra). Resumable. The model sees the repository name, the path, the comment body and the tail of its
diff hunk; never another labeller's answer or any check output.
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

QUESTION = """A maintainer of the public GitHub repository {repo} told a pull request written by an AI coding \
agent that it duplicates something that already exists in the repository. Read the comment and the end of the \
diff it was attached to, and say what kind of existing thing the maintainer points at.

Kinds:
- function: an existing function, method or utility (including a method of an existing class or object) \
already does what the new code does, and the new code should call it (possibly with small changes) instead.
- type: an existing definition should be reused rather than called: a type, interface, enum, constant, data \
list, schema, annotation, mock or fixture, or a whole class declared again.
- extract: the new code repeats a block that already exists elsewhere, and the maintainer asks to move the \
shared part into a new common function or base (there is no ready-made function to call as is).
- test: the duplication is in tests (a test case, setup or assertion that repeats an existing test).
- other: none of these (a design suggestion, unclear, or not about duplication).

File: {path}
Comment:
<<<
{body}
>>>
End of the diff hunk (the comment is on its last line):
<<<
{hunk}
>>>

Answer with JSON only: {{"kind": "function" | "type" | "extract" | "test" | "other"}}"""

KINDS = {"function", "type", "extract", "test", "other"}
FIELDS = ["comment_id", "kind", "model", "note"]
LOCK = threading.Lock()


def prompt(item):
    return QUESTION.format(repo=item["repo"], path=item["path"], body=item["body"], hunk=item["hunk_tail"])


def parse(text):
    m = re.search(r"\{[^{}]*\"kind\"[^{}]*\}", text, re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    kind = str(obj.get("kind", "")).strip().lower()
    return kind if kind in KINDS else None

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
    kind, note = None, ""
    for _ in range(2):
        try:
            kind = parse(ask(prompt(item), model))
        except Exception as err:  # recorded; the comment is retried on the next run
            note = f"error: {err}"[:200]
        if kind:
            break
    with LOCK:
        writer.writerow({"comment_id": item["comment_id"], "kind": kind or "", "model": model, "note": note})
        out.flush()
        print(item["comment_id"], kind or "-", flush=True)


def targets(agreed):
    with open(agreed, newline="") as f:
        return {r["comment_id"] for r in csv.DictReader(f) if r["class"] == "existing" and r["bot"] != "1"}


def main(src, agreed, dst, workers="4"):
    model = os.environ.get("MODEL", "gpt-5.6-terra")
    want = targets(agreed)
    done = set()
    if os.path.exists(dst):
        with open(dst, newline="") as f:
            done = {row["comment_id"] for row in csv.DictReader(f) if row["kind"] in KINDS}
    items = [json.loads(line) for line in open(src)]
    todo = [it for it in items if str(it["comment_id"]) in want and str(it["comment_id"]) not in done]
    print(f"{len(want)} comments, {len(todo)} to label", flush=True)
    new = not os.path.exists(dst)
    with open(dst, "a", newline="") as out:
        writer = csv.DictWriter(out, FIELDS)
        if new:
            writer.writeheader()
        with ThreadPoolExecutor(int(workers)) as pool:
            for it in todo:
                pool.submit(label, it, model, writer, out)


if __name__ == "__main__":
    main(*sys.argv[1:5])
