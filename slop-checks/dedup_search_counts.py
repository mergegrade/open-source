"""Per-run search counts from Claude Code session logs (dedup/LINEHINT-SEARCH-PREREGISTRATION.md).

  python -E -s dedup_search_counts.py COMMIT_TASKS.csv X_FILES.json OUT.csv RUNS.jsonl [RUNS.jsonl ...]

RUNS.jsonl rows need task, cond, session_id, uses_x, cost, added_lines (the full run files kept outside git).
X_FILES.json maps task -> list of repository paths where X is defined (from dedup_x_files.py).
The CSV holds counts only, no code text.
"""
import csv
import glob
import json
import os
import re
import sys

SEARCH_BASH = re.compile(r"(^|[\s|;&(])(grep|rg|find|git\s+grep)\b")
REFUSED = re.compile(r"approval|permission|denied|not allowed|can't be checked|changes directory", re.I)


def session(sid):
    paths = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}.jsonl"))
    uses, results = {}, {}
    for line in open(paths[0]) if paths else []:
        m = json.loads(line).get("message") or {}
        for it in m.get("content") if isinstance(m.get("content"), list) else []:
            if it.get("type") == "tool_use":
                uses.setdefault(it["id"], it)
            elif it.get("type") == "tool_result":
                results.setdefault(it["tool_use_id"], it)
    return uses, results


def read_paths(cmd, sed=False, cwd=""):
    """Files a Bash command prints, as (paths, new cwd). cat/head/tail as preregistered; with sed=True also `sed -n`
    (sensitivity). `cd` is followed, within the command and (via the returned cwd) across commands; paths come out
    relative to the repository root when they are not absolute."""
    verbs = ("cat", "head", "tail", "sed") if sed else ("cat", "head", "tail")
    got = []
    for part in re.split(r"&&|;|\|\||\|", cmd):
        w = part.split()
        if not w:
            continue
        if w[0] == "cd" and len(w) > 1:
            cwd = w[1] if w[1].startswith("/") else os.path.normpath(os.path.join(cwd, w[1]))
            continue
        if w[0] in verbs and (w[0] != "sed" or "-n" in w):
            for a in w[1:]:
                if a.startswith("-") or a.startswith(">") or re.fullmatch(r"[\d,$p;'\"]+", a) or "/dev/" in a:
                    continue
                if "/" in a or re.search(r"\.\w{1,5}$", a):
                    got.append(a if a.startswith("/") else os.path.normpath(os.path.join(cwd, a)))
    return got, cwd


def opened_in_order(uses, results, sed=False):
    """(order, path) for every successful Read and cat/head/tail (sed=True: also sed -n), and the last edit's order."""
    order, last_edit, cwd, got = 0, -1, "", []
    for uid, use in uses.items():
        order += 1
        name, i = use["name"], use.get("input", {})
        ok = not results.get(uid, {}).get("is_error")
        if name in ("Edit", "Write", "MultiEdit", "NotebookEdit") and ok:
            last_edit = order
        if name == "Read" and ok:
            got.append((order, os.path.normpath(i.get("file_path", ""))))
        if name == "Bash":
            paths, new_cwd = read_paths(i.get("command", ""), sed, cwd)
            cwd = new_cwd  # a cd sticks even when a later part of the command fails
            if ok:
                got += [(order, p) for p in paths]
    return got, last_edit


def terms(use):
    i = use.get("input", {})
    if use["name"] == "Grep":
        return [i.get("pattern", "")]
    if use["name"] == "Glob":
        return [i.get("pattern", "")]
    cmd = i.get("command", "")
    found = []
    for part in re.split(r"\|\||&&|\||;", cmd):
        if SEARCH_BASH.search(part):
            q = re.findall(r"'([^']*)'|\"([^\"]*)\"", part)
            found += [a or b for a, b in q] or [w for w in part.split()[1:] if not w.startswith("-")][:1]
    return found


def counts(row, x, x_files):
    uses, results = session(row["session_id"])
    searches, term_set, refused, opened, x_out, x_file_opened = 0, set(), 0, set(), False, False
    opened_sed = set()
    for uid, use in uses.items():
        name, i = use["name"], use.get("input", {})
        res = results.get(uid, {})
        text = json.dumps(res.get("content"))
        if res.get("is_error") and REFUSED.search(text):
            refused += 1
        is_search = name in ("Grep", "Glob") or (name == "Bash" and SEARCH_BASH.search(i.get("command", "")))
        if is_search:
            searches += 1
            term_set.update(t for t in terms(use) if t)
        if name == "Read":
            opened.add(os.path.normpath(i.get("file_path", "")))
        if name == "Bash" and re.match(r"\s*(cd \S+ && )?(cat|head|tail)\s", i.get("command", "")):
            opened.update(os.path.normpath(w) for w in i["command"].split()[1:] if not w.startswith("-") and "/" in w)
        if x and re.search(rf"\b{re.escape(x)}\b", text) and not res.get("is_error"):
            x_out = True
    opened_sed = {p for _, p in opened_in_order(uses, results, sed=True)[0]}
    for f in opened:
        if any(f.endswith(os.path.normpath(xf)) for xf in x_files):
            x_file_opened = True
    return {"searches": searches, "distinct_terms": len(term_set), "refused": refused, "files_opened": len(opened),
            "x_in_tool_output": x_out, "x_file_opened": x_file_opened if x_files else None,
            # sensitivity, not preregistered: also counts `sed -n` prints and any cat/head/tail inside a pipeline
            "files_opened_sed": len(opened_sed),
            "x_file_opened_sed": any(f.endswith(os.path.normpath(xf)) for f in opened_sed for xf in x_files)
            if x_files else None}


def main():
    tasks_csv, x_files_path, out = sys.argv[1:4]
    xs = {r["task"]: r["x"] for r in csv.DictReader(open(tasks_csv)) if r["status"] == "task"}
    x_files = json.load(open(x_files_path)) if os.path.exists(x_files_path) else {}
    rows = {}
    for path in sys.argv[4:]:
        for line in open(path):
            r = json.loads(line)
            if not r.get("copied_from") and r.get("session_id"):
                rows[(r["task"], r["cond"])] = r
    fields = ["task", "cond", "uses_x", "cost", "added_lines", "searches", "distinct_terms", "refused", "files_opened",
              "x_in_tool_output", "x_file_opened", "files_opened_sed", "x_file_opened_sed"]
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for (task, cond), r in sorted(rows.items()):
            w.writerow({"task": task, "cond": cond, "uses_x": r.get("uses_x"), "cost": r.get("cost"),
                        "added_lines": r.get("added_lines"), **counts(r, xs.get(task), x_files.get(task, []))})


if __name__ == "__main__":
    main()
