"""Second labeller for step 0' of SLOPC2-PREREGISTRATION.md: the shape of each agreed `function` comment.

  python3 -I slopc2_shape_codex.py slop1c-items.jsonl slopc-kinds-agreed.csv slopc2-shape-codex.csv [workers]

Labels only the comments whose agreed kind (step 0 of check C) is `function`. Same codex command and isolation as
slopc_kind_codex.py. The model sees the repository name, the path, the comment body and the tail of its diff hunk;
never another labeller's answer or any check output.
"""
import csv
import json
import os
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

from slopc_kind_codex import ask

QUESTION = """A maintainer of the public GitHub repository {repo} told a pull request written by an AI coding \
agent that an existing function, method or utility in the repository already does what the new code does, and \
that the new code should call it. Read the comment and the end of the diff it was attached to, and describe the \
maintainer's request.

- scope: how much of the new code the maintainer wants replaced by the call.
  "whole": the whole new function or the whole added block; "lines": some lines of it; "expression": a single \
expression or statement.
- fit: how the existing function would be used, as the maintainer describes it or as the diff suggests.
  "as_is": called as it is; "small": called with small adjustments around it (different arguments, a line or \
two of glue); "change": the existing function itself would have to be changed or extended first.
- named: the name of the existing function the maintainer points at, as written in the comment (just the \
function or method name, without the class, module or arguments), or "" if the comment names none.

File: {path}
Comment:
<<<
{body}
>>>
End of the diff hunk (the comment is on its last line):
<<<
{hunk}
>>>

Answer with JSON only: {{"scope": "whole" | "lines" | "expression", "fit": "as_is" | "small" | "change", \
"named": "<name or empty>"}}"""

SCOPES = {"whole", "lines", "expression"}
FITS = {"as_is", "small", "change"}
FIELDS = ["comment_id", "scope", "fit", "named", "model", "note"]
LOCK = threading.Lock()


def parse(text):
    m = re.search(r"\{[^{}]*\"scope\"[^{}]*\}", text, re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    scope, fit = str(obj.get("scope", "")).strip().lower(), str(obj.get("fit", "")).strip().lower()
    if scope not in SCOPES or fit not in FITS:
        return None
    return {"scope": scope, "fit": fit, "named": str(obj.get("named", "")).strip()}


def label(item, model, writer, out):
    ans, note = None, ""
    for _ in range(2):
        try:
            ans = parse(ask(QUESTION.format(repo=item["repo"], path=item["path"], body=item["body"],
                                            hunk=item["hunk_tail"]), model))
        except Exception as err:  # recorded; retried on the next run
            note = f"error: {err}"[:200]
        if ans:
            break
    ans = ans or {"scope": "", "fit": "", "named": ""}
    with LOCK:
        writer.writerow({"comment_id": item["comment_id"], **ans, "model": model, "note": note})
        out.flush()
        print(item["comment_id"], ans["scope"] or "-", ans["fit"], ans["named"], flush=True)


def main(src, kinds, dst, workers="4"):
    model = os.environ.get("MODEL", "gpt-5.6-terra")
    with open(kinds, newline="") as f:
        want = {r["comment_id"] for r in csv.DictReader(f) if r["kind"] == "function"}
    done = set()
    if os.path.exists(dst):
        with open(dst, newline="") as f:
            done = {r["comment_id"] for r in csv.DictReader(f) if r["scope"] in SCOPES}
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
