"""Check C2, call-site judgement (SLOPC2-PREREGISTRATION.md), run on the Mac mini with Claude Code.

  python3 -I slopc2_judge.py pairs.csv out.csv [workers]

Same pairs, code fetching, model command and isolation as check C (slopc_judge.py); only the question and the
answer change. The model sees the new code with its file line numbers and one existing function, and answers
whether some of the new lines could be replaced by a call to that function, which lines, the call, and how well
the function fits as it is. Env: JUDGE_MODEL (default haiku), JUDGE_CMD, RAW_CACHE. Resumable.
"""
import csv
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import slopc_judge as base

QUESTION = """You are reviewing a pull request in the GitHub repository {repo}. A reviewer wants to know whether \
the NEW code re-implements, in some of its lines, something an EXISTING function in the repository already does, \
so that those lines could be replaced by a call to the existing function. The lines do not have to be the whole \
new code: a few lines or a single expression count.

NEW {what} in {new_path} (file line numbers on the left):
```
{new_code}
```

EXISTING function `{cand_name}` in {cand_path} (lines {cand_start}-{cand_end}), as it was before the pull request:
```
{cand_code}
```

Answer "yes" if some lines of the new code do the job of the existing function, so that a call to it could \
replace them. Answer "no" if they merely look alike, follow the same pattern for different data, only share \
common library calls, or do different jobs.
If "yes", give:
- "lines": the first and last file line numbers of the new code that the call would replace,
- "call": the call exactly as it would appear in the new code,
- "fit": "as_is" if the existing function can be called as it is, "small" if the call needs only small \
adjustments around it (different arguments, a line or two of glue), "change" if the existing function itself \
would have to be changed first.

Answer with JSON only: {{"verdict": "yes" | "no", "lines": [first, last], "call": "<the call, or empty>", \
"fit": "as_is" | "small" | "change" | ""}}"""

FIELDS = ["pair_id", "key", "verdict", "first", "last", "call", "fit", "call_ok", "already_calls", "ms", "model", "note"]
LOCK = threading.Lock()


def numbered(text, start, end):
    rows = text.split("\n")[int(start) - 1:int(end)]
    out = [f"{int(start) + i:>5}  {row}" for i, row in enumerate(rows[:base.MAX_LINES])]
    if len(rows) > base.MAX_LINES:
        out.append("      ... (cut)")
    return "\n".join(out)


def prompt(p):
    new_text = base.fetch(p["repo"], p["head"], p["new_path"])
    cand_code = base.lines(base.fetch(p["repo"], p["base"], p["cand_path"]), p["cand_start"], p["cand_end"])
    what = f"function `{p['new_name']}`" if p["unit"] == "function" else f"lines added inside the existing function `{p['new_name']}`"
    text = QUESTION.format(repo=p["repo"], what=what, new_path=p["new_path"],
                           new_code=numbered(new_text, p["new_start"], p["new_end"]), cand_name=p["cand_name"],
                           cand_path=p["cand_path"], cand_start=p["cand_start"], cand_end=p["cand_end"], cand_code=cand_code)
    return text, new_text


def parse(text):
    """The first JSON object with a verdict (the call may hold braces, so decode from each `{`)."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = dec.raw_decode(text[m.start():])
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict) or "verdict" not in obj:
            continue
        v = str(obj.get("verdict", "")).strip().lower()
        if v not in ("yes", "no"):
            return None
        first = last = ""
        span = obj.get("lines")
        if isinstance(span, list) and span and all(isinstance(x, (int, float)) for x in span):
            first, last = int(min(span)), int(max(span))
        fit = str(obj.get("fit", "")).strip().lower()
        return {"verdict": v, "first": first, "last": last, "call": str(obj.get("call", "")).strip(),
                "fit": fit if fit in ("as_is", "small", "change") else ""}
    return None


def already_calls(new_text, ans, name):
    """1 if the lines the model would replace already call `name`."""
    if ans["first"] == "":
        return 0
    span = "\n".join(new_text.split("\n")[ans["first"] - 1:ans["last"]])
    return int(re.search(r"(?<![\w$])" + re.escape(name) + r"\s*(?:<[^()]*>)?\s*\(", span) is not None)


def judge(p, writer, out):
    ans, note, ms, new_text = None, "", 0, ""
    for _ in range(2):
        try:
            text, new_text = prompt(p)
            t0 = time.time()
            reply = base.ask(text)
            ms = int((time.time() - t0) * 1000)
            ans = parse(reply)
            if not ans:
                note = "unparsed: " + " ".join(reply.split())[:180]
        except Exception as err:  # recorded; retried on the next run
            note = f"error: {err}"[:200]
        if ans:
            note = ""
            break
    row = {"pair_id": base.pair_id(p), "key": p["key"], "verdict": "", "first": "", "last": "", "call": "", "fit": "",
           "call_ok": 0, "already_calls": 0, "ms": ms, "model": base.MODEL, "note": note}
    if ans:
        yes = ans["verdict"] == "yes"
        row.update(verdict=ans["verdict"], first=ans["first"], last=ans["last"], call=ans["call"][:300], fit=ans["fit"],
                   call_ok=base.call_ok(ans["call"], p) if yes else 0,
                   already_calls=already_calls(new_text, ans, p["cand_name"]) if yes else 0)
    with LOCK:
        writer.writerow(row)
        out.flush()
        print(p["key"], p["new_name"], "->", p["cand_name"], row["verdict"] or "-", row["fit"], flush=True)


def main(src, dst, workers="6"):
    done = set()
    if os.path.exists(dst):
        with open(dst, newline="") as f:
            done = {r["pair_id"] for r in csv.DictReader(f) if r["verdict"]}
    with open(src, newline="") as f:
        pairs = list(csv.DictReader(f))
    todo, seen = [], set()
    for p in pairs:
        pid = base.pair_id(p)
        if pid not in done and pid not in seen:
            seen.add(pid)
            todo.append(p)
    print(f"{len(pairs)} pairs, {len(todo)} to judge", flush=True)
    new = not os.path.exists(dst)
    with open(dst, "a", newline="") as out:
        writer = csv.DictWriter(out, FIELDS)
        if new:
            writer.writeheader()
        with ThreadPoolExecutor(int(workers)) as pool:
            for p in todo:
                pool.submit(judge, p, writer, out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
