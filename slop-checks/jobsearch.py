"""Finding existing functions by what they do (dedup/JOBSEARCH-PREREGISTRATION.md). No agent runs.

  python -E -s jobsearch.py prep  dev|main CACHE_DIR WORK_DIR   fetch, index (line_hint), diff; no model calls
  python -E -s jobsearch.py run   dev|main CACHE_DIR OUT.csv     steps (Sonnet), arms A, B, C (Haiku), counts

prep keeps per task, in CACHE_DIR outside git: the base functions as line_hint indexes them (name, path, start,
signature, first doc line, the first lines of the body), the functions the diff edits, the baseline's top 100 per
query, the diff for the step describer (test files left out) and the names the changed files call at the base.
Repositories are fetched at depth 1 into WORK_DIR and deleted after use. run writes step sentences, guessed names,
summaries and picks to CACHE_DIR (never git) and one row of ranks and counts per task to OUT.csv.
"""
import concurrent.futures
import csv
import gzip
import json
import os
import posixpath
import random
import re
import shutil
import statistics
import subprocess
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import line_hint  # noqa: E402
from dedup_hint import words  # noqa: E402
from reuse_lib import signature  # noqa: E402
from slopc_functions import checked, family  # noqa: E402

# Frozen caps (preregistration): lists of at most MAX_STEPS steps x TOP candidates; pools of at most POOL_CAP.
MAX_STEPS = 8
TOP = 5
POOL_CAP = 300
A_FOR_C = 50
BODY_FOR_C = 100
BASE_FOR_C = 100
GUESSES = 10
# Model inputs, not decisions: describer diff size, body lines a summary sees, functions per summary call.
DIFF_CHARS = 90000
BODY_LINES = 40
BODY_CHARS = 2500
SUMMARY_BATCH = 25
STOP_USD = 15.0
MIN_FREE_GB = 4.5
SEED = 20261218
csv.field_size_limit(1 << 30)

DEV = {("ioBroker/ioBroker.js-controller", "3087"), ("microsoft/vscode-pull-request-github", "7859"),
       ("PrairieLearn/PrairieLearn", "13283"), ("CherryHQ/cherry-studio", "11379"), ("camunda/camunda-modeler", "5459"),
       ("open-metadata/OpenMetadata", "25055")}
# O runs (LINEHINT-OPEN-RESULTS.md) without X whose tool output never contained X's name.
O_NEVER_SAW_X = {"A:AndyMik90/Aperant#1846", "A:PolicyEngine/policyengine-us#6897", "A:astronomer/astronomer-cosmos#2467",
                 "A:concord-consortium/codap#2422", "A:intersystems-community/vscode-objectscript#1732",
                 "A:vltpkg/vltpkg#1061"}

SYSTEM = "You are a careful code analyst. Follow the instructions exactly and output only the JSON that is asked for."

DESCRIBE = """Below is a code change (a git diff; test files are left out). Split the code it adds or changes into at most 8 steps: the separate jobs the new code does. Prefer jobs that are general enough that other code in the same repository might already do them (for example "run a shell command and return its output", "check whether an attribute's type is numeric", "build a cache key from a name and a version").

For each step give:
- "file": the file path as written in the diff,
- "lines": the new-file line range of the step, like "120-138",
- "job": one plain English sentence saying what the step does.

The "job" sentence must describe behaviour in ordinary words. Do not use any identifier, function name, variable name, type name, file name or string literal that appears in the diff, and do not use code formatting.

Output only JSON of this shape: {"steps": [{"file": "...", "lines": "...", "job": "..."}]}

The diff:
"""

GUESS = """Each step below describes a job that some new code does in a {lang} repository whose functions are usually named in {style}. For each step, guess {n} names that an existing function doing that job could have in this repository, in that language and naming style, most likely first. Give only function or method names, no class prefixes and no parentheses.

Output only JSON of this shape: {{"guesses": {{"1": ["name", ...], "2": [...]}}}}

Steps:
{steps}"""

SUMMARIZE = """For each function below, write one line saying what it does: its behaviour, what it takes and what it returns or changes, in plain words. Describe what the body does; do not just repeat or rephrase the function's name.

Output only JSON of this shape: {{"summaries": {{"<id>": "one line", ...}}}} with one entry for every id below.

{functions}"""

PICK = """Each step below describes a job that some new code does. Below the steps is a list of functions that already exist in the same repository, each with {what}. For each step, pick up to 5 existing functions that already do that job or a part of it, so that the new code could call them instead of doing it again, best first. Pick none for a step if nothing fits.

Output only JSON of this shape: {{"picks": {{"1": [<id>, ...], "2": [...]}}}} using the numeric ids of the list.

Steps:
{steps}

Existing functions:
{pool}"""

_JSON = re.compile(r"\{.*\}", re.S)


# ---------------------------------------------------------------- tasks

def dev_tasks():
    f = {(r["repo"], r["pr"]): r for r in csv.DictReader(open(os.path.join(HERE, "reuse-f.csv")))}
    x = {(r["repo"], r["pr"]): r["x"] for r in csv.DictReader(open(os.path.join(HERE, "reuse-tasks.csv"))) if r["status"] == "task"}
    for key in sorted(DEV):
        yield {"task": f"D:{key[0]}#{key[1]}", "repo": key[0], "base": f[key]["base"], "commented": f[key]["commented"],
               "x": [n for n in x[key].split(";") if n]}


def main_tasks():
    for r in csv.DictReader(open(os.path.join(HERE, "dedup/commit-tasks.csv"))):
        if r["status"] == "task":
            yield {"task": r["task"], "repo": r["repo"], "base": r["base"], "commented": r["commented"], "x": [r["x"]]}


def tasks(which):
    out = list(dev_tasks() if which == "dev" else main_tasks())
    for t in out:
        if not (re.fullmatch(r"[0-9a-f]{40}", t["base"]) and re.fullmatch(r"[0-9a-f]{40}", t["commented"])
                and re.fullmatch(r"[\w.-]+/[\w.-]+", t["repo"])):
            raise SystemExit(f"bad task row {t['task']}")
    return out


def cache_path(cache, task):
    return os.path.join(cache, re.sub(r"[^\w.-]", "_", task["task"]))


# ---------------------------------------------------------------- prep (no model)

def git(d, *args):
    return subprocess.run(["git", *args], cwd=d, capture_output=True, check=True).stdout.decode("utf8", "replace")


def free_gb(path):
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize / 1e9


def describer_diff(d, base, commented):
    """-U3 diff of checked source files only (tests, generated and vendored code left out), capped at DIFF_CHARS."""
    names = [p for p in git(d, "diff", "--name-only", "-M", base, commented, "--").split("\n") if p]
    keep = [p for p in names if checked(p) and family(p)]
    parts, total, cut = [], 0, False
    for p in keep:
        one = git(d, "diff", "--no-color", "-U3", "-M", base, commented, "--", p)
        if total + len(one) > DIFF_CHARS:
            cut = True
            continue
        parts.append(one)
        total += len(one)
    return "".join(parts), keep, cut


def prep_one(task, work):
    d = os.path.join(work, re.sub(r"[^\w.-]", "_", task["repo"]))
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    try:
        git(d, "init", "-q")
        git(d, "remote", "add", "origin", f"https://github.com/{task['repo']}.git")
        for sha in (task["base"], task["commented"]):
            git(d, "fetch", "-q", "--depth", "1", "--no-tags", "origin", sha)
        base, com = task["base"], task["commented"]
        diff0 = git(d, "diff", "--no-color", "-U0", "-M", base, com, "--")
        index, bm = line_hint.build_index(d, base)
        skip = line_hint.edited_functions(diff0, index)
        baseline, base_top5 = [], []
        for q in line_hint.queries(diff0):
            sc = bm.scores(q["features"])
            order = sorted((i for i in sc if sc[i] > 0 and (index[i]["path"], index[i]["start"]) not in skip),
                           key=lambda i: (-sc[i], index[i]["path"], index[i]["start"]))
            baseline.append(order[:BASE_FOR_C])
            base_top5.append([index[i]["name"] for i in order[:line_hint.TOP]])
        ddiff, changed, cut = describer_diff(d, base, com)
        hunks = line_hint.parse_diff(diff0)
        dirs = {posixpath.dirname(p) for h in hunks for p in (h["path"], h["old_path"]) if p}
        calls = set()
        for p in {h["old_path"] for h in hunks if h["old_path"]}:
            try:
                calls |= set(line_hint._IDENT_CALL.findall(git(d, "show", f"{base}:{p}")))
            except subprocess.CalledProcessError:
                pass
        fns = [{"name": f["name"], "path": f["path"], "start": f["start"], "sig": signature(f), "doc": f["doc"],
                "body": "\n".join(f["text"].split("\n")[:BODY_LINES])[:BODY_CHARS],
                "edited": (f["path"], f["start"]) in skip} for f in index]
        return {"task": task["task"], "x": task["x"], "fns": fns, "baseline": baseline, "baseline_top5": base_top5,
                "diff": ddiff, "diff_cut": cut, "changed": changed, "dirs": sorted(dirs), "base_calls": sorted(calls)}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def prep(which, cache, work):
    os.makedirs(cache, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    for t in tasks(which):
        out = cache_path(cache, t) + ".prep.json.gz"
        if os.path.exists(out):
            continue
        while free_gb(work) < MIN_FREE_GB:
            raise SystemExit(f"disk guard: {free_gb(work):.1f} GB free")
        t0 = time.time()
        r = prep_one(t, work)
        with gzip.open(out, "wt") as fh:
            json.dump(r, fh)
        x_defs = sum(1 for f in r["fns"] if f["name"] in t["x"])
        base_found = any(n in t["x"] for top in r["baseline_top5"] for n in top)
        print(t["task"], "fns", len(r["fns"]), "x_defs", x_defs, "queries", len(r["baseline"]), "line_hint_has_x",
              base_found, "diff", len(r["diff"]), "cut" if r["diff_cut"] else "", f"{int(time.time() - t0)}s", flush=True)


# ---------------------------------------------------------------- model calls

class Ledger:
    def __init__(self, path):
        self.path = path
        self.spent = sum(json.loads(l)["cost"] or 0 for l in open(path)) if os.path.exists(path) else 0.0

    def add(self, what, cost, secs):
        self.spent += cost or 0
        with open(self.path, "a") as fh:
            fh.write(json.dumps({"what": what, "cost": cost, "secs": secs}) + "\n")


def claude(model, prompt, ledger, what, cwd, tries=2):
    if ledger.spent >= STOP_USD:
        raise SystemExit(f"stop: spent ${ledger.spent:.2f}")
    cmd = ["claude", "-p", "--model", model, "--output-format", "json", "--setting-sources", "", "--strict-mcp-config",
           "--disable-slash-commands", "--tools", "", "--no-session-persistence", "--system-prompt", SYSTEM]
    for k in range(tries):
        t0 = time.time()
        out = subprocess.run(cmd, cwd=cwd, input=prompt, capture_output=True, text=True, timeout=900)
        try:
            d = json.loads(out.stdout)
        except json.JSONDecodeError:
            d = {}
        ledger.add(what, d.get("total_cost_usd"), int(time.time() - t0))
        m = _JSON.search(d.get("result") or "")
        if m and not d.get("is_error"):
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
    raise RuntimeError(f"{what}: no JSON after {tries} tries")


def lang_style(r):
    fams = [family(p) for p in r["changed"]]
    fam = max(set(fams), key=fams.count) if fams else "js"
    lang = {"js": "TypeScript/JavaScript", "py": "Python", "java": "Java"}[fam]
    names = [f["name"] for f in r["fns"] if family(f["path"]) == fam and f["name"][:1].islower()]
    snake = sum(1 for n in names if "_" in n.strip("_"))
    camel = sum(1 for n in names if re.search(r"[a-z][A-Z]", n))
    return lang, ("snake_case" if snake > camel else "camelCase")


def steps_text(steps):
    return "\n".join(f"{k}. {s['job']}" for k, s in enumerate(steps, 1))


def ids_of(picks, key, pool_ids):
    out = []
    for v in (picks.get(str(key)) or picks.get(key) or [])[:TOP]:
        try:
            v = int(v)
        except (TypeError, ValueError):
            continue
        if 0 <= v < len(pool_ids) and pool_ids[v] not in out:
            out.append(pool_ids[v])
    return out


def bm25_order(docs, query, ids):
    idx = line_hint.Index(docs)
    sc = idx.scores(query)
    return sorted(range(len(ids)), key=lambda i: (-sc.get(i, 0.0), i))


def interleave(lists, cap):
    out, seen = [], set()
    for k in range(max((len(x) for x in lists), default=0)):
        for x in lists:
            if k < len(x) and x[k] not in seen:
                seen.add(x[k])
                out.append(x[k])
                if len(out) >= cap:
                    return out
    return out


def run_task(t, cache, ledger, cwd):
    base = cache_path(cache, t)
    r = json.load(gzip.open(base + ".prep.json.gz", "rt"))
    fns = r["fns"]
    live = [i for i, f in enumerate(fns) if not f["edited"]]
    xs = set(t["x"])
    model_out = base + ".model.json"
    m = json.load(open(model_out)) if os.path.exists(model_out) else {}

    def save():
        json.dump(m, open(model_out, "w"))

    # shared step descriptions (Sonnet; the diff only)
    if "steps" not in m:
        got = claude("sonnet", DESCRIBE + r["diff"], ledger, f"{t['task']} steps", cwd)
        m["steps"] = [s for s in got.get("steps", []) if isinstance(s, dict) and s.get("job")][:MAX_STEPS]
        save()
    steps = m["steps"]
    if not steps:
        raise RuntimeError("no steps")
    stext = steps_text(steps)

    # A: guessed names, BM25 over name tokens
    if "guesses" not in m:
        lang, style = lang_style(r)
        got = claude("haiku", GUESS.format(lang=lang, style=style, n=GUESSES, steps=stext), ledger, f"{t['task']} A", cwd)
        m["guesses"] = {str(k): [str(n) for n in (got.get("guesses", {}).get(str(k)) or [])][:GUESSES]
                        for k in range(1, len(steps) + 1)}
        save()
    name_docs = [words(fns[i]["name"]) for i in live]
    a_lists, a_long = [], []
    for k in range(1, len(steps) + 1):
        q = [w for n in m["guesses"].get(str(k), []) for w in words(n)]
        idx = line_hint.Index(name_docs)
        sc = idx.scores(q)
        order = [live[i] for i in sorted((i for i in sc if sc[i] > 0), key=lambda i: (-sc[i], fns[live[i]]["path"], fns[live[i]]["start"]))]
        a_lists.append(order[:TOP])
        a_long.append(order[:A_FOR_C])

    # B: nearby pool, Haiku picks from name, signature, first doc line
    dirs, calls = set(r["dirs"]), set(r["base_calls"])
    b_pool = [i for i in live if posixpath.dirname(fns[i]["path"]) in dirs or fns[i]["name"] in calls]
    meta_docs = [words(f"{fns[i]['name']} {fns[i]['sig']} {fns[i]['doc']}") for i in b_pool]
    b_caps = []
    for s in steps:
        order = bm25_order(meta_docs, words(s["job"]), b_pool)
        b_caps.append([b_pool[i] for i in order[:POOL_CAP]])
    if "b_picks" not in m:
        m["b_picks"] = {}
        groups = [(list(range(1, len(steps) + 1)), b_caps[0])] if len(b_pool) <= POOL_CAP else \
                 [([k], b_caps[k - 1]) for k in range(1, len(steps) + 1)]
        for ks, pool in groups:
            if not pool:
                continue
            lines = "\n".join(f"{j}. {fns[i]['name']}({fns[i]['sig']})" + (f" - {fns[i]['doc']}" if fns[i]["doc"] else "")
                              for j, i in enumerate(pool))
            st = "\n".join(f"{n}. {steps[k - 1]['job']}" for n, k in enumerate(ks, 1))
            got = claude("haiku", PICK.format(what="its name, parameters and the first line of its doc comment",
                                              steps=st, pool=lines), ledger, f"{t['task']} B", cwd)
            for n, k in enumerate(ks, 1):
                m["b_picks"][str(k)] = ids_of(got.get("picks", {}), n, pool)
        save()
    b_lists = [m["b_picks"].get(str(k), []) for k in range(1, len(steps) + 1)]

    # C: pool by priority, Haiku summaries, Haiku picks
    body_docs = [words(fns[i]["body"]) for i in live]
    body_lists = []
    for s in steps:
        idx = line_hint.Index(body_docs)
        sc = idx.scores(words(s["job"]))
        body_lists.append([live[i] for i in sorted((i for i in sc if sc[i] > 0), key=lambda i: (-sc[i], i))][:BODY_FOR_C])
    b_ranked = interleave(b_caps, len(b_pool))
    base_lists = [[i for i in q if not fns[i]["edited"]] for q in r["baseline"]]
    c_pool = []
    # each part is a per-task total, taken round-robin over the steps (or queries) in rank order
    for part in (interleave(a_long, A_FOR_C), b_ranked, interleave(body_lists, BODY_FOR_C), interleave(base_lists, BASE_FOR_C)):
        for i in part:
            if i not in c_pool and len(c_pool) < POOL_CAP:
                c_pool.append(i)
    m.setdefault("summaries", {})
    todo = [i for i in c_pool if str(i) not in m["summaries"]]
    batches = [todo[k:k + SUMMARY_BATCH] for k in range(0, len(todo), SUMMARY_BATCH)]

    def summarize(batch):
        text = "\n\n".join(f"id {i}: {fns[i]['name']}\n```\n{fns[i]['body']}\n```" for i in batch)
        got = claude("haiku", SUMMARIZE.format(functions=text), ledger, f"{t['task']} C-sum", cwd)
        return {str(k): str(v) for k, v in (got.get("summaries") or {}).items()}

    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        for got in ex.map(summarize, batches):
            m["summaries"].update(got)
    save()
    if "c_picks" not in m:
        lines = "\n".join(f"{j}. {fns[i]['name']} - {m['summaries'].get(str(i), '(no summary)')}" for j, i in enumerate(c_pool))
        got = claude("haiku", PICK.format(what="its name and a one-line summary of what it does", steps=stext, pool=lines),
                     ledger, f"{t['task']} C", cwd)
        m["c_picks"] = {str(k): ids_of(got.get("picks", {}), k, c_pool) for k in range(1, len(steps) + 1)}
        save()
    c_lists = [m["c_picks"].get(str(k), []) for k in range(1, len(steps) + 1)]

    def score(lists):
        ranks = [p + 1 for lst in lists for p, i in enumerate(lst) if fns[i]["name"] in xs]
        size = len({i for lst in lists for i in lst})
        return (1 if ranks else 0), (min(ranks) if ranks else ""), size

    a, b, c = score(a_lists), score(b_lists), score(c_lists)
    base_found = int(any(n in xs for top in r["baseline_top5"] for n in top))
    x_defs = [i for i, f in enumerate(fns) if f["name"] in xs]
    return {"task": t["task"], "x": ";".join(sorted(xs)), "x_defined": len(x_defs),
            "x_edited": int(bool(x_defs) and all(fns[i]["edited"] for i in x_defs)), "steps": len(steps),
            "diff_cut": int(r["diff_cut"]), "a_found": a[0], "a_rank": a[1], "a_size": a[2],
            "b_pool": len(b_pool), "b_x_in_pool": int(any(fns[i]["name"] in xs for i in b_pool)),
            "b_found": b[0], "b_rank": b[1], "b_size": b[2],
            "c_pool": len(c_pool), "c_x_in_pool": int(any(fns[i]["name"] in xs for i in c_pool)),
            "c_found": c[0], "c_rank": c[1], "c_size": c[2], "union_found": int(a[0] or b[0] or c[0]),
            "line_hint_found_recomputed": base_found, "o_never_saw_x": int(t["task"] in O_NEVER_SAW_X), "status": "ok"}


KEYS = ["task", "x", "x_defined", "x_edited", "steps", "diff_cut", "a_found", "a_rank", "a_size", "b_pool", "b_x_in_pool",
        "b_found", "b_rank", "b_size", "c_pool", "c_x_in_pool", "c_found", "c_rank", "c_size", "union_found",
        "line_hint_found_recomputed", "o_never_saw_x", "cost", "status", "error"]


def run(which, cache, out):
    ledger = Ledger(os.path.join(cache, f"ledger-{which}.jsonl"))
    cwd = os.path.join(cache, "empty")
    os.makedirs(cwd, exist_ok=True)
    rows = []
    for t in tasks(which):
        before = ledger.spent
        try:
            row = run_task(t, cache, ledger, cwd)
        except SystemExit:
            raise
        except Exception as err:  # recorded per task
            row = {"task": t["task"], "x": ";".join(t["x"]), "status": "error", "error": str(err)[:200]}
        row["cost"] = round(ledger.spent - before, 4)
        rows.append(row)
        print({k: row.get(k) for k in ("task", "a_found", "b_x_in_pool", "b_found", "c_x_in_pool", "c_found",
                                        "a_size", "b_size", "c_size", "cost", "status", "error")}, flush=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, KEYS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    ok = [r for r in rows if r["status"] == "ok"]
    for arm in "abc":
        print(arm, "found", sum(r[f"{arm}_found"] for r in ok), "of", len(rows), "median size",
              statistics.median([r[f"{arm}_size"] for r in ok]) if ok else "")
    print("union", sum(r["union_found"] for r in ok), "B pool recall", sum(r["b_x_in_pool"] for r in ok),
          "C pool recall", sum(r["c_x_in_pool"] for r in ok), f"spent ${ledger.spent:.2f}")


if __name__ == "__main__":
    random.seed(SEED)
    if sys.argv[1] == "prep":
        prep(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        run(sys.argv[2], sys.argv[3], sys.argv[4])
