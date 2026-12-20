"""Aid builders and prechecks for the six-aids study (dedup/SIXAIDS-PREREGISTRATION.md, "The six aids").

  python -E -s dedup/sixaids_aids.py a-pass    TASKS.jsonl WORK AIDS_DIR M3_STATE M4_STATE  # A: one pass per repository
  python -E -s dedup/sixaids_aids.py a-records TASKS.jsonl WORK AIDS_DIR          # A: records before each base
  python -E -s dedup/sixaids_aids.py a-notes   TASKS.jsonl WORK AIDS_DIR LEDGER   # A: Haiku lines, reuse.md, precheck
  python -E -s dedup/sixaids_aids.py b-index   TASKS.jsonl WORK AIDS_DIR LEDGER [--dry]  # B: helpers.md, precheck
  python -E -s dedup/sixaids_aids.py c-precheck TASKS.jsonl WORK AIDS_DIR          # C: chains and proxy
  python -E -s dedup/sixaids_aids.py e-lessons TASKS.jsonl AIDS_DIR D_SAMPLE.csv D_LABELS.csv   # R and E files
  python -E -s dedup/sixaids_aids.py f-precheck TASKS.jsonl WORK AIDS_DIR          # F: 50 pairs for the reader

AIDS_DIR is on the Mac (notes text); each step also writes a counts-only CSV, AIDS_DIR/sixaids-<aid>-precheck.csv,
which is the file copied into dedup/. Every aid is built from the task's base commit and from records dated before it.
D (missed-copy detector) is dedup/sixaids_missed.py; F's commands are dedup/mg_tools.py.
"""
import csv
import json
import os
import random
import re
import statistics
import subprocess
import sys
import time

import sixaids_lib as L

ts, m2, m3 = L.ts, L.m2, L.m3
A_PRS_LISTED_PAGES = 2  # up to 200 merged PRs listed before the base date
A_MAX_LINES = 200
A_WORDS = 12
B_BODY = 20  # the M cap on X
B_MAX_TOKENS = 20000
C_MIN_CHAIN, C_MAX_CHAIN = 3, 5
F_PAIRS = 50
RULE_LINE = "If a function in this repository already does what you need, call it instead of writing a new one."
STORY = "On {date}, a fix to {fix} missed its copy in {copy}, so the same bug stayed there."


def load(path):
    return [json.loads(l) for l in open(path)]


def slug(task):
    return re.sub(r"[^\w.-]", "_", task["task"])


def tdir(aids, task):
    d = os.path.join(aids, slug(task))
    os.makedirs(d, exist_ok=True)
    return d


def write_csv(path, rows, keys):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def by_repo(tasks):
    out = {}
    for t in tasks:
        out.setdefault(t["repo"], []).append(t)
    return out


def function_body(repo, sha, path, name, want_lines=None):
    """(start, end, text) of the function `name` in `path` at `sha` closest to `want_lines` body lines."""
    text = repo.show(sha, path)
    if not text:
        return None
    best = None
    for f in L.extract(path, text):
        if f["name"] != name:
            continue
        if best is None or (want_lines is not None and abs(f["end"] - f["start"] - want_lines) <
                            abs(best["end"] - best["start"] - want_lines)):
            best = f
    return (best["start"], best["end"], best["text"]) if best else None


# ---------------------------------------------------------------- A: reuse notes from reviews and earlier reuse

A_PASS_SECONDS = 45 * 60
A_PAGES = 10  # the search API lists at most 1,000 results


def a_one(full, until, work, out_dir, m3_state, m4_state):
    """Child: one repository's pass (SIXAIDS Amendment 3). R records with comments before `until`, then merged PRs
    older than `until`, newest first, by the Amendment 3 M rules. Written as they are found, so a kill keeps them."""
    gh = ts.GH(print)
    repo = ts.Repo(work, full)
    os.makedirs(out_dir, exist_ok=True)
    try:
        saved = ts.UNTIL
        ts.UNTIL = until
        try:
            _c, _m, conf, _ex = ts.source_r(gh, full, repo, {"r_matches": []}, print)
        finally:
            ts.UNTIL = saved
        with open(os.path.join(out_dir, "r.jsonl"), "w") as fh:
            for c in conf:
                pr = gh.get(f"repos/{full}/pulls/{c['pr']}") or {}
                if pr.get("merged_at"):
                    fh.write(json.dumps({"src": "R", "pr": c["pr"], "when": pr["merged_at"], "x": c["x"],
                                         "path": c["x_def_path"]}) + "\n")
        repo.close()
        known = {}
        for st in (m3_state, m4_state):
            f = os.path.join(st, full.replace("/", "__") + ".json")
            if os.path.exists(f):
                for r in json.load(open(f)).get("rows", []):
                    known.setdefault(r["pr"], []).append(r)
        mpath, prog = os.path.join(out_dir, "m.jsonl"), os.path.join(out_dir, "m-checked.txt")
        open(mpath, "w").close()

        def on_checked(n, rows):
            with open(mpath, "a") as fh:
                for r in rows:
                    fh.write(json.dumps({"src": "M", "pr": r["pr"], "when": r["merged_at"], "x": r["x"],
                                         "path": r["x_def_path"], "reused": r.get("reused", 0)}) + "\n")
            with open(prog, "w") as fh:
                fh.write(str(n))

        m3.count_repo(gh, full, repo, print, merged=f"<{until}", pages=A_PAGES, max_checked=10 ** 9, with_dates=True,
                      known=known, on_checked=on_checked)
        open(os.path.join(out_dir, "done"), "w").close()
    except SystemExit as e:
        print(f"stopped: {e}", flush=True)
        sys.exit(3)
    finally:
        repo.close()


def a_pass(tasks_path, work, aids, m3_state, m4_state):
    """Parent: one child per repository, killed at 45 minutes; one repository at a time."""
    import shutil
    import signal
    rows = []
    for full, mine in by_repo(load(tasks_path)).items():
        out_dir = os.path.join(aids, "a-pass", full.replace("/", "__"))
        until = max(t["base_date"] for t in mine)
        if not os.path.exists(os.path.join(out_dir, "status.json")):
            if ts.free_gb(work) < ts.MIN_FREE_GB:
                raise SystemExit(f"disk guard: {ts.free_gb(work):.1f} GB free")
            t0 = time.time()
            p = subprocess.Popen([sys.executable, "-E", "-s", "-u", os.path.abspath(__file__), "a-one", full, until, work,
                                  out_dir, m3_state, m4_state], start_new_session=True)
            try:
                code = p.wait(timeout=A_PASS_SECONDS)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
                code = None
            shutil.rmtree(os.path.join(work, full.replace("/", "__")), ignore_errors=True)
            if code == 3:
                raise SystemExit("disk guard in a pass")
            prog = os.path.join(out_dir, "m-checked.txt")
            st = {"repo": full, "until": until, "status": "done" if os.path.exists(os.path.join(out_dir, "done"))
                  else ("killed_45min" if code is None else f"exit_{code}"),
                  "prs_checked": int(open(prog).read()) if os.path.exists(prog) else 0,
                  "minutes": round((time.time() - t0) / 60, 1)}
            os.makedirs(out_dir, exist_ok=True)
            json.dump(st, open(os.path.join(out_dir, "status.json"), "w"))
            print(json.dumps(st), flush=True)
        rows.append(json.load(open(os.path.join(out_dir, "status.json"))))
    write_csv(os.path.join(aids, "sixaids-a-pass.csv"), rows, ["repo", "until", "status", "prs_checked", "minutes"])


def a_records(tasks_path, work, aids):
    """Per task: the repository's pass records merged before the task's base, other than the task's own PR, whose X
    still exists at the task's base. Saved as AIDS/<task>/a-records.json."""
    for full, mine in by_repo(load(tasks_path)).items():
        out_dir = os.path.join(aids, "a-pass", full.replace("/", "__"))
        recs_all = []
        for name in ("r.jsonl", "m.jsonl"):
            f = os.path.join(out_dir, name)
            if os.path.exists(f):
                recs_all += [json.loads(l) for l in open(f) if l.strip()]
        repo = ts.Repo(work, full)
        try:
            for t in mine:
                out = os.path.join(tdir(aids, t), "a-records.json")
                recs = [r for r in recs_all if r["when"] < t["base_date"] and r["pr"] != t["pr"]]
                keep = []
                if recs:
                    if not repo.fetch(t["base"]):
                        raise RuntimeError(f"fetch {full} {t['base']}")
                    defs = {}
                    for r in recs:
                        if r["x"] not in defs:
                            defs[r["x"]] = {p for p, _ in repo.definitions(t["base"], r["x"], set())}
                        if r["path"] in defs[r["x"]]:
                            keep.append(r)
                json.dump(keep, open(out, "w"))
                print(f"{t['task']}: A records {len(recs)}, at base {len(keep)}", flush=True)
        finally:
            repo.close()


def a_notes(tasks_path, work, aids, ledger_path):
    ledger = L.Ledger(ledger_path)
    rows = []
    for full, mine in by_repo(load(tasks_path)).items():
        repo = ts.Repo(work, full)
        try:
            for t in mine:
                d = tdir(aids, t)
                recs = json.load(open(os.path.join(d, "a-records.json")))
                recs.sort(key=lambda r: r["when"], reverse=True)
                seen, picked = set(), []
                for r in recs:
                    k = (r["path"], r["x"])
                    if k not in seen:
                        seen.add(k)
                        picked.append(r)
                picked = picked[:A_MAX_LINES]
                if picked and not repo.fetch(t["base"]):
                    raise RuntimeError(f"fetch {full} {t['base']}")
                bodies = {}
                for r in picked:
                    fb = function_body(repo, t["base"], r["path"], r["x"])
                    if fb:
                        bodies[(r["path"], r["x"])] = fb[2]
                desc = L.describe(bodies, A_WORDS, ledger, f"A:{t['task']}", work) if bodies else {}
                lines = [f"- {desc[k]} -> {k[0]}:{k[1]}" for k in [(r["path"], r["x"]) for r in picked] if k in desc]
                os.makedirs(os.path.join(d, L.NOTES_DIR), exist_ok=True)
                with open(os.path.join(d, L.NOTES_DIR, "reuse.md"), "w") as fh:
                    fh.write("\n".join(lines) + ("\n" if lines else ""))
                has_x = (t["x_def_path"], t["x"]) in {(r["path"], r["x"]) for r in picked if (r["path"], r["x"]) in desc}
                rows.append({"task": t["task"], "repo": full, "split": t["split"], "a_lines": len(lines),
                             "a_records": len(recs), "a_has_x": int(has_x)})
        finally:
            repo.close()
    n_x = sum(r["a_has_x"] for r in rows)
    write_csv(os.path.join(aids, "sixaids-a-precheck.csv"), rows, ["task", "repo", "split", "a_records", "a_lines", "a_has_x"])
    ok = n_x >= 15 and n_x >= 0.2 * len(rows)
    print(json.dumps({"aid": "A", "tasks": len(rows), "x_in_notes": n_x, "pass": ok, "spent": round(ledger.spent, 2)}))


# ---------------------------------------------------------------- B: index of small functions by what they do

def small_functions(repo, sha):
    """[(path, name, start, signature, body text)] of functions with at most 20 body lines in non-test source files."""
    files = [p for p in L.ts.git(repo.d, "ls-tree", "-r", "--name-only", sha, check=False).split("\n")
             if p and ts.source_file(p) and not m2.FIXTURE.search(p)]
    out = []
    for p in files:
        text = repo.show(sha, p)
        if text is None or len(text) > 512 * 1024:
            continue
        try:
            fns = L.extract(p, text)
        except Exception:
            continue
        for f in fns:
            if f["end"] - f["start"] <= B_BODY:
                sig = " ".join(f["text"].split("\n", 1)[0].split())[:160]
                out.append((p, f["name"], f["start"], sig, f["text"]))
    return out


def dir_of(path, depth):
    parts = os.path.dirname(path).split("/") if os.path.dirname(path) else []
    return "/".join(parts[:depth]) if depth is not None else "/".join(parts)


def dir_file(d):
    return (d.replace("/", "__") or "_root") + ".md"


def b_layout(fns, desc, dsum, depth):
    """helpers.md text and {dir file: text} at a directory depth cap (None: no merging)."""
    by_dir = {}
    for p, name, start, sig, _ in fns:
        if (p, name, start) in desc:
            by_dir.setdefault(dir_of(p, depth), []).append(f"- {desc[(p, name, start)]} -> {p}:{name}({sig})")
    top = [f"- {d or '.'} ({len(v)} functions): {dsum.get((d, depth), '')} -> {L.NOTES_DIR}/helpers/{dir_file(d)}"
           for d, v in sorted(by_dir.items())]
    head = ("Small functions in this repository, by directory. Open a directory's file to see its functions as "
            "`- what it does -> path:name(signature)`.\n\n")
    return head + "\n".join(top) + "\n", {dir_file(d): "\n".join(v) + "\n" for d, v in by_dir.items()}


def b_index(tasks_path, work, aids, ledger_path, dry=False):
    ledger = L.Ledger(ledger_path)
    tasks = load(tasks_path)
    per_task = {}
    for full, mine in by_repo(tasks).items():
        repo = ts.Repo(work, full)
        cache_path = os.path.join(aids, f"b-desc-{full.replace('/', '__')}.json")
        cache = {tuple(json.loads(k)): v for k, v in json.load(open(cache_path)).items()} if os.path.exists(cache_path) else {}
        try:
            for t in mine:
                if not repo.fetch(t["base"]):
                    raise RuntimeError(f"fetch {full} {t['base']}")
                fns = small_functions(repo, t["base"])
                # descriptions are cached by (path, name, body), so later tasks of a repository only describe changes
                need = {(p, name, start): body for p, name, start, sig, body in fns if (p, name, body) not in cache}
                if dry:
                    print(f"{t['task']}: small functions {len(fns)}, to describe {len(need)}, "
                          f"~{sum(len(b) for b in need.values()) // 4} input tokens", flush=True)
                    continue
                got = L.describe(need, None, ledger, f"B:{t['task']}", work)
                for (p, name, start), v in got.items():
                    cache[(p, name, need[(p, name, start)])] = v
                json.dump({json.dumps(list(k)): v for k, v in cache.items()}, open(cache_path, "w"))
                desc = {(p, name, start): cache[(p, name, body)] for p, name, start, sig, body in fns
                        if (p, name, body) in cache}
                per_task[t["task"]] = (t, fns, desc)
        finally:
            repo.close()
    if dry:
        return
    # depth cap: none first, then merge up one level until the median helpers.md size is at most 20,000 tokens
    max_depth = max((len(os.path.dirname(p).split("/")) for _, (t, fns, d) in per_task.items() for p, *_ in fns), default=0)
    depth, dsum = None, {}
    while True:
        sizes = []
        for task, (t, fns, desc) in per_task.items():
            top, _ = b_layout(fns, desc, dsum, depth)
            sizes.append(len(top) // 4)
        if not sizes or statistics.median(sizes) <= B_MAX_TOKENS or depth == 0:
            break
        depth = max_depth - 1 if depth is None else depth - 1
        max_depth = depth
    rows = []
    for task, (t, fns, desc) in per_task.items():
        dirs = {}
        for p, name, start, sig, _ in fns:
            if (p, name, start) in desc:
                dirs.setdefault(dir_of(p, depth), []).append(desc[(p, name, start)])
        for dname, lines in dirs.items():
            if (dname, depth) not in dsum:
                got = L.haiku_json(L.DIR_SUMMARY.format(items="\n".join(f"- {x}" for x in lines[:200])), ledger,
                                   f"Bdir:{t['task']}:{dname}", work)
                dsum[(dname, depth)] = " ".join(str(got.get("summary", "")).split()[:20])
        top, files = b_layout(fns, desc, dsum, depth)
        d = tdir(aids, t)
        hd = os.path.join(d, L.NOTES_DIR, "helpers")
        os.makedirs(hd, exist_ok=True)
        with open(os.path.join(d, L.NOTES_DIR, "helpers.md"), "w") as fh:
            fh.write(top)
        for name, text in files.items():
            with open(os.path.join(hd, name), "w") as fh:
                fh.write(text)
        xfile = files.get(dir_file(dir_of(t["x_def_path"], depth)), "")
        rows.append({"task": task, "repo": t["repo"], "split": t["split"], "b_functions": len(desc),
                     "b_dirs": len(files), "b_helpers_tokens": len(top) // 4, "b_has_x": int(f"-> {t['x_def_path']}:{t['x']}(" in xfile),
                     "b_depth_cap": "" if depth is None else depth})
    write_csv(os.path.join(aids, "sixaids-b-precheck.csv"), rows,
              ["task", "repo", "split", "b_functions", "b_dirs", "b_helpers_tokens", "b_depth_cap", "b_has_x"])
    n_x = sum(r["b_has_x"] for r in rows)
    med = statistics.median([r["b_helpers_tokens"] for r in rows]) if rows else None
    print(json.dumps({"aid": "B", "tasks": len(rows), "x_in_dir_file": n_x, "median_helpers_tokens": med,
                      "depth_cap": depth, "pass": bool(rows) and n_x >= 0.8 * len(rows) and med <= B_MAX_TOKENS,
                      "spent": round(ledger.spent, 2)}))


# ---------------------------------------------------------------- C: notes the agent keeps for itself

def chains(tasks):
    """{repo: [task ids in base-date order]} for repositories with at least 3 tasks, at most 5 per chain."""
    out = {}
    for full, mine in by_repo(tasks).items():
        if len(mine) >= C_MIN_CHAIN:
            out[full] = [t["task"] for t in sorted(mine, key=lambda t: t["base_date"])][:C_MAX_CHAIN]
    return out


def c_precheck(tasks_path, work, aids):
    tasks = load(tasks_path)
    by_id = {t["task"]: t for t in tasks}
    gh = ts.GH(print)
    rows = []
    for full, ids in chains(tasks).items():
        repo = ts.Repo(work, full)
        try:
            for k, tid in enumerate(ids):
                t = by_id[tid]
                hit = False
                for prev in ids[:k]:
                    p = by_id[prev]
                    files = ts.pr_files(gh, full, p["pr"])
                    for f in files:
                        if ts.call_lines(ts.added_lines(f.get("patch")), t["x"]):
                            hit = True
                        if f["filename"] == t["x_def_path"] and f.get("patch") and repo.fetch(p["base"]):
                            fb = function_body(repo, p["base"], t["x_def_path"], t["x"])
                            if fb and any(fb[0] <= ln <= fb[1] for ln in old_changed_lines(f["patch"])):
                                hit = True
                    if hit:
                        break
                rows.append({"task": tid, "repo": full, "split": t["split"], "chain_pos": k + 1, "chain_len": len(ids),
                             "x_in_earlier_diff": int(hit) if k else ""})
        finally:
            repo.close()
    later = [r for r in rows if r["chain_pos"] > 1]
    n_hit = sum(r["x_in_earlier_diff"] for r in later)
    write_csv(os.path.join(aids, "sixaids-c-precheck.csv"), rows,
              ["task", "repo", "split", "chain_pos", "chain_len", "x_in_earlier_diff"])
    print(json.dumps({"aid": "C", "chains": len(chains(tasks)), "later_tasks": len(later), "x_in_earlier_diff": n_hit,
                      "pass": bool(later) and n_hit >= 15 and n_hit >= 0.25 * len(later)}))


def old_changed_lines(patch):
    out, old = [], None
    for l in (patch or "").split("\n"):
        m = re.match(r"@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@", l)
        if m:
            old = int(m.group(1))
            continue
        if old is None:
            continue
        if l.startswith("-"):
            out.append(old)
            old += 1
        elif l.startswith("+"):
            continue
        else:
            old += 1
    return out


# ---------------------------------------------------------------- R and E: lessons files

def e_lessons(tasks_path, aids, cands_csv, labels_csv):
    """R: the rule line. E: the rule plus up to 3 stories from D cases both readers labelled yes, dated before base."""
    cands = {r["cand"]: r for r in csv.DictReader(open(cands_csv))}
    labels = list(csv.DictReader(open(labels_csv)))
    yes = [cands[r["cand"]] for r in labels if r["reader1"] == "yes" and r["reader2"] == "yes" and r["cand"] in cands]
    rows = []
    for t in load(tasks_path):
        d = tdir(aids, t)
        os.makedirs(os.path.join(d, L.NOTES_DIR), exist_ok=True)
        with open(os.path.join(d, "lessons-R.md"), "w") as fh:
            fh.write(RULE_LINE + "\n")
        mine = sorted([c for c in yes if c["repo"] == t["repo"] and c["date"] < t["base_date"]],
                      key=lambda c: c["date"], reverse=True)[:3]
        stories = [STORY.format(date=c["date"][:10], fix=f"{c['fix_path']}:{c['fix_function'] or '(top level)'}",
                                copy=f"{c['copy_path']}:{c['copy_function'] or '(top level)'}") for c in mine]
        with open(os.path.join(d, "lessons-E.md"), "w") as fh:
            fh.write(RULE_LINE + "\n" + ("\n" + "\n".join(stories) + "\n" if stories else ""))
        rows.append({"task": t["task"], "repo": t["repo"], "split": t["split"], "e_stories": len(stories)})
    write_csv(os.path.join(aids, "sixaids-e-precheck.csv"), rows, ["task", "repo", "split", "e_stories"])
    n = sum(1 for r in rows if r["e_stories"])
    print(json.dumps({"aid": "E", "tasks_with_story": n, "pass": n >= 15}))


# ---------------------------------------------------------------- F: callers and tests

def f_precheck(tasks_path, work, aids):
    """50 (repository, name) pairs, seed 20261221: mg-callers output and a `git grep -w` listing, for one reader;
    and the share of tasks whose X has at least one test file (mg-tests)."""
    tasks = load(tasks_path)
    pairs = sorted({(t["repo"], t["x"], t["base"]) for t in tasks})
    random.Random(L.SEED).shuffle(pairs)
    pairs = pairs[:F_PAIRS]
    out_dir = os.path.join(aids, "f-precheck")
    os.makedirs(out_dir, exist_ok=True)
    tool = os.path.join(L.DEDUP, "mg_tools.py")
    rows, test_rows = [], []
    for full, mine in by_repo(tasks).items():
        repo = ts.Repo(work, full)
        try:
            for t in mine:
                if not repo.fetch(t["base"]):
                    raise RuntimeError(f"fetch {full}")
                wt = os.path.join(work, "f-wt")
                subprocess.run(["git", "worktree", "add", "-q", "--detach", wt, t["base"]], cwd=repo.d, check=True,
                               capture_output=True)
                try:
                    tests = subprocess.run([sys.executable, "-E", "-s", tool, "tests", t["x"]], cwd=wt, capture_output=True,
                                           text=True).stdout.split("\n")
                    tests = [l for l in tests if l.strip() and not l.startswith("(")]
                    test_rows.append({"task": t["task"], "repo": full, "split": t["split"], "x_test_files": len(tests)})
                    for k, (r, name, base) in enumerate(pairs):
                        if r != full or base != t["base"]:
                            continue
                        got = subprocess.run([sys.executable, "-E", "-s", tool, "callers", name], cwd=wt,
                                             capture_output=True, text=True).stdout
                        grep = L.hgit(wt, "grep", "-n", "-w", "-F", "-e", name).stdout
                        with open(os.path.join(out_dir, f"pair{k:02d}.txt"), "w") as fh:
                            fh.write(f"# {full} {name} at {base}\n\n## mg-callers\n{got}\n## git grep -w\n{grep}")
                        rows.append({"pair": k, "repo": full, "name": name, "callers_listed": sum(1 for l in got.split("\n") if l and not l.startswith("(")),
                                     "grep_lines": len(grep.split("\n")) - 1, "reader_exact": ""})
                finally:
                    subprocess.run(["git", "worktree", "remove", "--force", wt], cwd=repo.d, capture_output=True)
        finally:
            repo.close()
    write_csv(os.path.join(aids, "sixaids-f-pairs.csv"), sorted(rows, key=lambda r: r["pair"]),
              ["pair", "repo", "name", "callers_listed", "grep_lines", "reader_exact"])
    write_csv(os.path.join(aids, "sixaids-f-precheck.csv"), test_rows, ["task", "repo", "split", "x_test_files"])
    print(json.dumps({"aid": "F", "pairs": len(rows), "tasks_x_with_test": sum(1 for r in test_rows if r["x_test_files"]),
                      "tasks": len(test_rows)}))


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "a-one":
        a_one(*args[:6])
    elif cmd == "a-pass":
        a_pass(*args[:5])
    elif cmd == "a-records":
        a_records(*args[:3])
    elif cmd == "a-notes":
        a_notes(*args[:4])
    elif cmd == "b-index":
        b_index(*args[:4], dry="--dry" in args)
    elif cmd == "c-precheck":
        c_precheck(*args[:3])
    elif cmd == "e-lessons":
        e_lessons(*args[:4])
    elif cmd == "f-precheck":
        f_precheck(*args[:3])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
