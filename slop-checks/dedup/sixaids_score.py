"""Outcome scorer for one run (dedup/SIXAIDS-PREREGISTRATION.md, "Outcome").

score(wt, base, task, session_id) is called by the harness on the working tree after the agent stops, before teardown:
- uses_x: an added line of the final diff calls X, resolved as in TASKSOURCE-PLAN.md Amendment 3 (bare calls) and
  Amendment 2 rule 3 (member calls), onto X's defining file;
- opened_x_file: X's defining file read (Read tool, or cat/head/tail/sed of that file) before the last edit;
- near_copy: a new function whose normalised token 3-gram Jaccard with X is at least 0.5 (max_copy_jaccard kept);
- parse_ok: every changed Python, TypeScript or JavaScript file parses (Python ast, TypeScript parser);
- added_lines, files_changed, searches, files_opened from the diff and the session log.
Files under .agent-notes/ are not part of the change.
"""
import glob
import json
import os
import re
import shlex
import subprocess

import sixaids_lib as L

NEAR_COPY = 0.5
SEARCH_BASH = re.compile(r"^\s*(?:cd [^&;|]+&&\s*)?(grep|find|xargs\s+grep)\b")
OPEN_BASH = ("cat", "head", "tail", "sed")


def git(wt, *args):
    return subprocess.run(["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", *args], cwd=wt,
                          capture_output=True, text=True)


def final_diff(wt, base):
    git(wt, "add", "-A", "--", ".", f":(exclude){L.NOTES_DIR}")
    diff = git(wt, "diff", "--cached", "--no-ext-diff", "--no-textconv", "--no-color", "-U0", "-M", base, "--", ".",
               f":(exclude){L.NOTES_DIR}").stdout
    git(wt, "read-tree", "HEAD")
    return diff


def session_events(session_id):
    """Tool uses of the run, in order: [(tool, input)]."""
    out = []
    for path in glob.glob(os.path.expanduser(f"~/.claude/projects/*/{session_id}.jsonl")):
        for line in open(path, encoding="utf8", errors="replace"):
            try:
                m = json.loads(line).get("message") or {}
            except ValueError:
                continue
            for it in m.get("content") if isinstance(m.get("content"), list) else []:
                if it.get("type") == "tool_use":
                    out.append((it.get("name"), it.get("input") or {}))
    return out


def _bash_targets(cmd, verbs):
    """File arguments of read commands in a Bash command line."""
    out = []
    for part in re.split(r"\|\||&&|[|;]", cmd or ""):
        try:
            words = shlex.split(part)
        except ValueError:
            words = part.split()
        if words and words[0] in verbs:
            out += [w for w in words[1:] if not w.startswith("-") and not re.fullmatch(r"\d+(,\d+)?p?|[\d,]+", w)]
    return out


def _norm(wt, p):
    p = os.path.normpath(os.path.join(wt, p)) if not os.path.isabs(p) else os.path.normpath(p)
    rw = os.path.realpath(wt)
    p = os.path.realpath(p) if os.path.exists(p) else p
    return os.path.relpath(p, rw) if p.startswith(rw) else p


def log_measures(wt, session_id, x_def_path):
    ev = session_events(session_id) if session_id else []
    opened, searches, last_edit, opened_at = set(), 0, -1, []
    for k, (tool, inp) in enumerate(ev):
        if tool in ("Edit", "Write", "MultiEdit"):
            last_edit = k
        if tool == "Read" and inp.get("file_path"):
            p = _norm(wt, inp["file_path"])
            opened.add(p)
            if p == x_def_path:
                opened_at.append(k)
        elif tool in ("Grep", "Glob"):
            searches += 1
        elif tool == "Bash":
            cmd = inp.get("command") or ""
            if SEARCH_BASH.search(cmd):
                searches += 1
            for t in _bash_targets(cmd, OPEN_BASH):
                p = _norm(wt, t)
                opened.add(p)
                if p == x_def_path:
                    opened_at.append(k)
    before = [k for k in opened_at if last_edit < 0 or k < last_edit]
    return {"opened_x_file": bool(before), "opened_x_file_any": bool(opened_at), "searches": searches,
            "files_opened": len(opened), "tool_uses": len(ev)}


def x_tokens(wt, base, task):
    text = git(wt, "show", f"{base}:{task['x_def_path']}").stdout
    best = None
    for f in L.extract(task["x_def_path"], text):
        if f["name"] == task["x"]:
            if best is None or abs((f["end"] - f["start"]) - int(task.get("x_body_lines") or 0)) < \
                    abs((best["end"] - best["start"]) - int(task.get("x_body_lines") or 0)):
                best = f
    return L.function_tokens(task["x_def_path"], text, best["start"], best["name"]) if best else None


def score(wt, base, task, session_id):
    diff = final_diff(wt, base)
    added = L.added_by_file(diff)
    repo = L.WorkRepo(wt)
    tree = L.WorkTree(repo)
    uses_x, n_added, parse_fail, near, max_j = False, 0, [], False, 0.0
    xt = x_tokens(wt, base, task)
    xg = L.ngrams(xt, 3) if xt else set()
    for path, lines in added.items():
        if L.family(path) is None:
            continue
        text = repo.show(None, path)
        if text is None:
            continue
        if L.ts.source_file(path):
            n_added += len(lines)
        ok = L.parses(path, text)
        if ok is False:
            parse_fail.append(path)
        if not uses_x:
            for name, recv in L.calls_in_lines([t for _, t in lines]):
                if name == task["x"] and L.resolves(repo, tree, name, recv, path, text, task["x_def_path"]):
                    uses_x = True
                    break
        if xg:
            old = git(wt, "show", f"{base}:{path}").stdout
            old_names = {f["name"] for f in L.extract(path, old)} if old else set()
            new_lines = {n for n, _ in lines}
            for f in L.extract(path, text):
                if f["name"] in old_names or not (new_lines & set(range(f["start"], f["end"] + 1))):
                    continue
                toks = L.function_tokens(path, text, f["start"], f["name"])
                if toks:
                    j = L.jaccard(L.ngrams(toks, 3), xg)
                    max_j = max(max_j, j)
                    near |= j >= NEAR_COPY
    return {"uses_x": uses_x, "added_lines": n_added, "files_changed": sorted(added), "parse_ok": not parse_fail,
            "parse_fail": parse_fail, "near_copy": near, "max_copy_jaccard": round(max_j, 3), "x_tokens_found": bool(xg),
            **log_measures(wt, session_id, task["x_def_path"]), "diff": diff[:40000]}
