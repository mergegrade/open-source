"""Check C, pair judgement (SLOPC-PREREGISTRATION.md), run on the Mac mini with Claude Code.

  python3 -I slopc_judge.py slopc-run-dev-pairs.csv slopc-judge-dev.csv [workers]

For each pair (a new function or added block, and one existing candidate) it reads both from GitHub at the
recorded commits (raw.githubusercontent.com, public repositories), asks the model whether the new code could be
a call to the existing function, and records the verdict, the proposed call and whether that call fits the
existing signature. The model gets the two pieces of code only: no repository access, no tools.

Env: JUDGE_MODEL (default haiku), JUDGE_CMD (default below), RAW_CACHE (~/.cache/slopc-raw). Resumable: pairs already judged with a verdict are skipped.
"""
import csv
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

MODEL = os.environ.get("JUDGE_MODEL", "haiku")
# No tools, no session, no user settings, plugins, MCP servers or slash commands: the model sees the prompt only
# (plus Claude Code's built-in system prompt, which no option removes without an API key).
CMD = shlex.split(os.environ.get("JUDGE_CMD", f'claude -p --model {MODEL} --output-format text --tools "" --no-session-persistence '
                                              f'--setting-sources "" --strict-mcp-config --disable-slash-commands'))
RAW = os.path.expanduser(os.environ.get("RAW_CACHE", "~/.cache/slopc-raw"))
MAX_LINES = 120
FIELDS = ["pair_id", "key", "verdict", "call", "call_ok", "ms", "model", "note"]
LOCK = threading.Lock()

QUESTION = """You are reviewing a pull request in the GitHub repository {repo}. Decide whether the NEW code \
re-implements something an EXISTING function in the repository already does, so that the new code, or most of \
it, could be replaced by a call to the existing function.

NEW {what} in {new_path} (lines {new_start}-{new_end}):
```
{new_code}
```

EXISTING function `{cand_name}` in {cand_path} (lines {cand_start}-{cand_end}), as it was before the pull request:
```
{cand_code}
```

Answer "yes" only if calling the existing function, with suitable arguments and at most a line or two of glue, \
would do the same job as the new code. Answer "partly" if only a small part overlaps, or the existing function \
would need changes first. Answer "no" if they merely look alike, follow the same pattern for different data, or \
do different jobs.
If "yes", write the call exactly as it would appear in the new code.

Answer with JSON only: {{"verdict": "yes" | "partly" | "no", "call": "<the call, or empty>"}}"""


def pair_id(p):
    raw = "|".join([p["key"], p["unit"], p["new_path"], p["new_start"], p["cand_path"], p["cand_start"], p["cand_name"]])
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def fetch(repo, sha, path):
    dst = os.path.join(RAW, repo.replace("/", "__"), sha, path)
    if os.path.exists(dst):
        return open(dst, encoding="utf8", errors="replace").read()
    url = f"https://raw.githubusercontent.com/{repo}/{sha}/{urllib.request.quote(path)}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                text = r.read().decode("utf8", "replace")
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="utf8") as f:
        f.write(text)
    return text


def lines(text, start, end):
    part = text.split("\n")[int(start) - 1:int(end)]
    if len(part) > MAX_LINES:
        part = part[:MAX_LINES] + ["    ... (cut)"]
    return "\n".join(part)


def prompt(p):
    new_code = lines(fetch(p["repo"], p["head"], p["new_path"]), p["new_start"], p["new_end"])
    cand_code = lines(fetch(p["repo"], p["base"], p["cand_path"]), p["cand_start"], p["cand_end"])
    what = f"function `{p['new_name']}`" if p["unit"] == "function" else f"lines added inside the existing function `{p['new_name']}`"
    return QUESTION.format(repo=p["repo"], what=what, new_path=p["new_path"], new_start=p["new_start"], new_end=p["new_end"],
                           new_code=new_code, cand_name=p["cand_name"], cand_path=p["cand_path"],
                           cand_start=p["cand_start"], cand_end=p["cand_end"], cand_code=cand_code)


def parse(text):
    """The first JSON object with a verdict; the call may itself hold braces, so decode from each `{`."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = dec.raw_decode(text[m.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "verdict" in obj:
            v = str(obj.get("verdict", "")).strip().lower()
            return (v if v in ("yes", "partly", "no") else None), str(obj.get("call", "")).strip()
    return None, ""


def arg_count(call, name):
    """Top-level argument count of the first call to `name` in `call`, or None if there is none."""
    m = re.search(r"(?<![\w$])" + re.escape(name) + r"\s*(?:<[^()]*>)?\s*\(", call)
    if not m:
        return None
    depth, n, seen, i = 1, 0, False, m.end()
    while i < len(call) and depth:
        c = call[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and depth == 1:
            n += 1
        elif not c.isspace() and depth >= 1:
            seen = True
        i += 1
    return n + 1 if seen else 0


def call_ok(call, p):
    n = arg_count(call, p["cand_name"])
    if n is None:
        return 0
    lo = int(p["cand_params_min"] or 0)
    hi = int(p["cand_params_max"]) if p["cand_params_max"] != "" else None
    return int(n >= lo and (hi is None or n <= hi))


def ask(text):
    with tempfile.TemporaryDirectory() as empty:
        out = subprocess.run(CMD, cwd=empty, input=text, capture_output=True, text=True, timeout=600)
    if out.returncode:
        raise RuntimeError((out.stderr.strip().splitlines() or [f"exit {out.returncode}"])[-1])
    return out.stdout


def judge(p, writer, out):
    verdict, call, note, ms = None, "", "", 0
    for _ in range(2):
        try:
            text = prompt(p)
            t0 = time.time()
            reply = ask(text)
            verdict, call = parse(reply)
            ms = int((time.time() - t0) * 1000)
            if not verdict:
                note = "unparsed: " + " ".join(reply.split())[:180]
        except Exception as err:  # recorded; retried on the next run
            note = f"error: {err}"[:200]
        if verdict:
            note = ""
            break
    with LOCK:
        writer.writerow({"pair_id": pair_id(p), "key": p["key"], "verdict": verdict or "", "call": call[:300],
                         "call_ok": call_ok(call, p) if verdict == "yes" else 0, "ms": ms, "model": MODEL, "note": note})
        out.flush()
        print(p["key"], p["new_name"], "->", p["cand_name"], verdict or "-", flush=True)


def main(src, dst, workers="6"):
    done = set()
    if os.path.exists(dst):
        with open(dst, newline="") as f:
            done = {r["pair_id"] for r in csv.DictReader(f) if r["verdict"]}
    with open(src, newline="") as f:
        pairs = [p for p in csv.DictReader(f)]
    todo, seen = [], set()
    for p in pairs:
        pid = pair_id(p)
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
