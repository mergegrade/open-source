"""Build the six-aids tasks from the M scan (dedup/SIXAIDS-PREREGISTRATION.md, "Tasks").

  python -E -s dedup/sixaids_tasks.py M3.csv M3_REPOS.csv WORK_DIR OUT_TASKS.jsonl OUT_TASKS.csv

M3.csv is tasksource-m3.csv; rows counted under the cap of 5 per repository are the pool. For each PR:
- task text: the PR title and body, with X's name, X's path and any code block (fenced or inline) that calls X removed;
- left out if the remaining text still names X's file (its file name, or its path without the extension) or describes
  X's call site by line (the calling file's name followed by a line number);
- scope: with more than 3 changed non-test source files, only the calling file plus the changed files its added imports
  name; the text then says which files to change;
- split: repositories shuffled with seed 20261221; the first ones up to at least 30 tasks are development, the rest
  evaluation (evaluation < 40: the run stops after development).
OUT_TASKS.jsonl holds the task text and stays on the Mac; OUT_TASKS.csv holds locations and counts only.
"""
import csv
import json
import os
import random
import re
import sys

import sixaids_lib as L

ts, m3 = L.ts, L.m3
DEV_MIN = 30
EVAL_MIN = 40
SCOPE_MAX = 3
SCOPE_TEXT = "Change only these files: {files}."


def scrub(text, x, x_path):
    """Task text without X's name, X's path or code that calls X."""
    call = re.compile(rf"(?<![\w$]){re.escape(x)}\s*\(")
    text = re.sub(r"```.*?```", lambda m: "" if call.search(m.group(0)) else m.group(0), text or "", flags=re.S)
    text = re.sub(r"`[^`\n]*`", lambda m: "" if call.search(m.group(0)) else m.group(0), text)
    stem = re.sub(r"\.[^./]+$", "", x_path)
    for p in sorted({x_path, stem}, key=len, reverse=True):
        text = text.replace(p, "")
    text = re.sub(rf"(?<![\w$]){re.escape(x)}(?![\w$])", "", text)
    return re.sub(r"[ \t]+\n", "\n", re.sub(r"\n{3,}", "\n\n", text)).strip()


def leaks(text, x_path, call_path):
    """Why the scrubbed text still points at X, or None."""
    base = os.path.basename(x_path)
    stem_path = re.sub(r"\.[^./]+$", "", x_path)
    tail = "/".join(stem_path.split("/")[-2:])
    if re.search(rf"(?<![\w.-]){re.escape(base)}(?![\w-])", text) or (tail.count("/") and tail in text):
        return "names_x_file"
    cb = os.path.basename(call_path)
    cstem = re.sub(r"\.[^.]+$", "", cb)
    if re.search(rf"{re.escape(cb)}(?::|#L|\s+line\s+)\d+|{re.escape(cstem)}\.\w+:\d+", text, re.I):
        return "call_site_by_line"
    return None


def added_imports(patch, path):
    """Module specifiers (JS) or modules (Python) on added import lines of one file's patch."""
    lines = "\n".join(ts.added_lines(patch))
    if L.family(path) == "js":
        return re.findall(r"(?:from\s+|require\(\s*|import\(\s*|import\s+)['\"]([^'\"]+)['\"]", lines)
    return [m for m in re.findall(r"^\s*from\s+(\.*[\w.]*)\s+import\b", lines, re.M)] + \
        re.findall(r"^\s*import\s+([\w.]+)", lines, re.M)


def scope(repo, tree, files, call_path):
    src = [f for f in files if L.family(f["filename"]) and not ts.TEST.search(f["filename"])]
    if len(src) <= SCOPE_MAX:
        return None
    changed = {f["filename"] for f in src}
    tree.paths |= changed
    patch = next((f.get("patch") for f in src if f["filename"] == call_path), "")
    need = {call_path}
    for spec in added_imports(patch, call_path):
        if L.family(call_path) == "js":
            need |= {f for f, _ in tree.resolve_js(spec, call_path) if f in changed}
        else:
            need |= {p for p in tree.resolve_py(spec, call_path) if p in changed}
    return sorted(need)


def split(tasks):
    repos = sorted({t["repo"] for t in tasks})
    random.Random(L.SEED).shuffle(repos)
    n, dev = 0, set()
    for r in repos:
        if n >= DEV_MIN:
            break
        dev.add(r)
        n += sum(t["repo"] == r for t in tasks)
    for t in tasks:
        t["split"] = "dev" if t["repo"] in dev else "eval"
    n_eval = sum(t["split"] == "eval" for t in tasks)
    return {"dev": n, "eval": n_eval, "stop_after_dev": n_eval < EVAL_MIN}


def main():
    m3_csv, _m3_repos, work, out_jsonl, out_csv = sys.argv[1:6]
    pool = [r for r in csv.DictReader(open(m3_csv)) if r.get("counted_in_cap") == "1"]
    gh = ts.GH(print)
    tasks, left = [], []
    by_repo = {}
    for r in pool:
        by_repo.setdefault(r["repo"], []).append(r)
    for full, rows in by_repo.items():
        repo = ts.Repo(work, full)
        try:
            for r in rows:
                n = int(r["pr"])
                pr = gh.get(f"repos/{full}/pulls/{n}")
                if not pr:
                    left.append({**r, "reason": "pr_unavailable"})
                    continue
                base = pr["base"]["sha"]
                c = gh.get(f"repos/{full}/commits/{base}") or {}
                base_date = ((c.get("commit") or {}).get("committer") or {}).get("date")
                text = scrub((pr.get("title") or "") + "\n\n" + (pr.get("body") or ""), r["x"], r["x_def_path"])
                why = leaks(text, r["x_def_path"], r["path"])
                if why:
                    left.append({**r, "reason": why})
                    continue
                files = ts.pr_files(gh, full, n)
                sc = None
                n_src = sum(1 for f in files if L.family(f["filename"]) and not ts.TEST.search(f["filename"]))
                if n_src > SCOPE_MAX:
                    if not repo.fetch(base):
                        left.append({**r, "reason": "base_fetch_failed"})
                        continue
                    sc = scope(repo, m3.Tree(repo, base), files, r["path"])
                    text += "\n\n" + SCOPE_TEXT.format(files=", ".join(sc))
                tasks.append({"task": f"M:{full}#{n}", "repo": full, "pr": n, "base": base, "base_date": base_date,
                              "merged_at": pr.get("merged_at"), "x": r["x"], "x_def_path": r["x_def_path"],
                              "x_body_lines": r["x_body_lines"], "call_path": r["path"], "call_form": r["call_form"],
                              "n_src_files": n_src, "scope": sc, "prompt_task": text})
        finally:
            repo.close()
    info = split(tasks)
    with open(out_jsonl, "w") as fh:
        for t in tasks:
            fh.write(json.dumps(t) + "\n")
    keys = ["task", "repo", "pr", "base", "base_date", "x", "x_def_path", "call_path", "call_form", "n_src_files",
            "scoped_files", "split", "left_out"]
    with open(out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, keys)
        w.writeheader()
        for t in tasks:
            w.writerow({**{k: t.get(k) for k in keys}, "scoped_files": len(t["scope"]) if t["scope"] else "", "left_out": ""})
        for r in left:
            w.writerow({"task": f"M:{r['repo']}#{r['pr']}", "repo": r["repo"], "pr": r["pr"], "x": r["x"],
                        "x_def_path": r["x_def_path"], "call_path": r["path"], "call_form": r["call_form"],
                        "left_out": r["reason"]})
    print(json.dumps({"tasks": len(tasks), "left_out": len(left), **info}))


if __name__ == "__main__":
    main()
