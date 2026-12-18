"""Part-size search (dedup/PARTS-PREREGISTRATION.md): arm P (parts by name and job) and arm I (helper bodies inlined).
No agent runs.

  python -E -s parts.py prep dev|main CACHE_DIR WORK_DIR     fetch, line_hint index, arm I scores; no model calls
  python -E -s parts.py run  dev|main CACHE_DIR OUT.csv [THRESHOLD]

prep keeps per task in CACHE_DIR (outside git): the base functions as line_hint indexes them and its BM25 index
(bodies and call sites), the diff for the part lister (test files left out), the commented versions of changed source
files, and every helper's arm-I score. Repositories are fetched at depth 1 and deleted after use. run writes parts,
guesses, summaries and picks to CACHE_DIR and one row of ranks, scores and counts per task to OUT.csv.
"""
import concurrent.futures
import csv
import gzip
import json
import os
import pickle  # only for this script's own cache files in CACHE_DIR, written by prep on this machine
import re
import shutil
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jobsearch as js  # noqa: E402
import line_hint  # noqa: E402
import parts_norm  # noqa: E402
from dedup_hint import words  # noqa: E402
from reuse_lib import signature  # noqa: E402
from slopc_functions import checked, family  # noqa: E402

csv.field_size_limit(1 << 30)

# Frozen caps (preregistration)
MAX_PARTS = 20
PER_LEG = 10
PICKS = 2
LIST_CAP = 40
SUMMARY_CAP = 300
PICK_BATCH = 5
# Arm I threshold: fixed on the DEV tasks (see the freeze commit); passed on the command line until then.
I_THRESHOLD = 0.25

PARTS = """Below is a code change (a git diff; test files are left out). List at most 20 small parts of the code it adds. A part is ONE of: one condition, one computation, one call together with the preparation of its arguments, or one data transformation. A part is never a whole function or a whole feature: if a new function does several things, list each thing as its own part. Prefer parts that some existing helper in the same repository might already do (for example "run a shell command and return its output", "check whether an attribute type is numeric", "count the bits of a big integer", "build an error response with a status code").

For each part give:
- "file": the file path as written in the diff,
- "lines": the new-file line range of the part, like "120-124",
- "code_words": the identifiers, called names and string literals the part's code uses (up to 12),
- "job": one plain English sentence saying what the part does, without any identifier, function name, variable name, type name, file name or string literal from the diff.

Output only JSON of this shape: {"parts": [{"file": "...", "lines": "...", "code_words": ["..."], "job": "..."}]}

The diff:
"""

GUESS = """Each item below describes a small job done by new code in a {lang} repository whose functions are usually named in {style}. For each item, guess {n} names that an existing helper function doing that job could have in this repository, in that language and naming style, most likely first. Give only function or method names, no class prefixes and no parentheses.

Output only JSON of this shape: {{"guesses": {{"1": ["name", ...], "2": [...]}}}}

Items:
{items}"""

PICK = """Each part below is a small piece of new code, with its job in plain words, followed by a numbered list of functions that already exist in the same repository (name, parameters and a one-line summary of what each does). For each part, pick up to 2 existing functions that already do that part's job, so that the new code could call them instead, best first. Pick none for a part if nothing does the same job.

Output only JSON of this shape: {{"picks": {{"<part number>": [<candidate number>, ...]}}}}

{parts}"""


# ---------------------------------------------------------------- prep

def git(d, *args):
    return js.git(d, *args)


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
        base_top5 = []
        for q in line_hint.queries(diff0):
            sc = bm.scores(q["features"])
            order = sorted((i for i in sc if sc[i] > 0 and (index[i]["path"], index[i]["start"]) not in skip),
                           key=lambda i: (-sc[i], index[i]["path"], index[i]["start"]))
            base_top5.append([index[i]["name"] for i in order[:line_hint.TOP]])
        ddiff, changed, cut = js.describer_diff(d, base, com)
        added = {}
        for h in line_hint.parse_diff(diff0):
            if checked(h["path"]) and family(h["path"]) and h["added"]:
                added.setdefault(h["path"], set()).update(range(h["new_start"], h["new_start"] + h["new_n"]))
        new_text = {p: git(d, "show", f"{com}:{p}") for p in added}
        # arm I: helper bodies at the base
        xs = set(task["x"])
        by_path = {}
        for f in index:
            by_path.setdefault(f["path"], set()).add((f["start"], f["name"]))
        helpers, info = {}, {}
        for p, wanted in by_path.items():
            try:
                text = git(d, "show", f"{base}:{p}")
                got = parts_norm.helpers_of(p, text, wanted)
            except Exception:  # unreadable at base: no helpers from it
                continue
            for (start, name), (ok, toks, blines) in got.items():
                info[(p, start)] = (ok, len(toks), blines)
                if ok and (p, start) not in skip:
                    helpers[(p, start, name)] = toks
                elif name in xs:
                    helpers[(p, start, name)] = toks  # scored for the report only; never listed when not eligible
        hunks = []
        for p, lines in added.items():
            try:
                hunks += parts_norm.hunk_tokens(p, new_text[p], lines)
            except Exception:  # unparsable new file: no windows from it
                continue
        keep = {k for k in helpers if k[2] in xs}
        scores = parts_norm.score_all(helpers, hunks, keep)
        i_rows = []
        for (p, start, name), (s, at, where) in scores.items():
            ok, ntok, blines = info.get((p, start), (False, 0, 0))
            row = {"path": p, "start": start, "name": name, "score": round(s, 4), "eligible": bool(ok) and (p, start) not in skip,
                   "tokens": ntok, "body_lines": blines, "at": at}
            if name in xs:
                hk = next((t for a, t in hunks if a == at), None)
                row["x_tokens"] = helpers[(p, start, name)]
                row["x_window"] = hk[where[0]:where[0] + where[1]] if hk and where else None
            i_rows.append(row)
        x_info = [{"path": f["path"], "start": f["start"], "edited": (f["path"], f["start"]) in skip,
                   "helper": info.get((f["path"], f["start"]))} for f in index if f["name"] in xs]
        fns = [{"name": f["name"], "path": f["path"], "start": f["start"], "sig": signature(f), "doc": f["doc"],
                "body": "\n".join(f["text"].split("\n")[:js.BODY_LINES])[:js.BODY_CHARS],
                "edited": (f["path"], f["start"]) in skip} for f in index]
        return {"task": task["task"], "x": task["x"], "fns": fns, "bm": bm, "baseline_top5": base_top5, "diff": ddiff,
                "diff_cut": cut, "changed": changed, "new_text": new_text, "i_rows": i_rows, "x_info": x_info,
                "helpers": len([k for k in helpers if k[2] not in xs or info.get((k[0], k[1]), (False,))[0]]),
                "hunks": len(hunks)}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def prep(which, cache, work):
    os.makedirs(cache, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    for t in js.tasks(which):
        out = js.cache_path(cache, t) + ".parts.pkl.gz"
        if os.path.exists(out):
            continue
        if js.free_gb(work) < js.MIN_FREE_GB:
            raise SystemExit(f"disk guard: {js.free_gb(work):.1f} GB free")
        t0 = time.time()
        r = prep_one(t, work)
        with gzip.open(out, "wb") as fh:
            pickle.dump(r, fh)
        xr = [x for x in r["i_rows"] if x["name"] in t["x"]]
        print(t["task"], "fns", len(r["fns"]), "helpers", r["helpers"], "hunks", r["hunks"], "x", r["x_info"],
              "x_score", [(x["score"], x["eligible"]) for x in xr],
              "i>=.3", sum(1 for x in r["i_rows"] if x["eligible"] and x["score"] >= .3), f"{int(time.time() - t0)}s",
              flush=True)


# ---------------------------------------------------------------- run

def part_code(r, part):
    text = r["new_text"].get(part.get("file", ""), "")
    m = re.match(r"\s*(\d+)\s*(?:-\s*(\d+))?", str(part.get("lines", "")))
    if not text or not m:
        return ""
    a = int(m.group(1))
    b = int(m.group(2) or a)
    lines = text.split("\n")
    return "\n".join(lines[max(a - 1, 0):min(b, a + 39, len(lines))])


def old_summaries(cache_js, task, fns):
    """Summaries already written for these functions by JOBSEARCH arm C (same prompt), keyed by path, start, name."""
    p = js.cache_path(cache_js, task) + ".model.json"
    q = js.cache_path(cache_js, task) + ".prep.json.gz"
    if not (os.path.exists(p) and os.path.exists(q)):
        return {}
    m = json.load(open(p))
    old = json.load(gzip.open(q, "rt"))["fns"]
    by = {}
    for k, v in m.get("summaries", {}).items():
        if not str(k).isdigit() or int(k) >= len(old):
            continue
        f = old[int(k)]
        by[(f["path"], f["start"], f["name"])] = v
    return {i: by[(f["path"], f["start"], f["name"])] for i, f in enumerate(fns) if (f["path"], f["start"], f["name"]) in by}


def run_p(t, r, cache, ledger, cwd, cache_js):
    base = js.cache_path(cache, t)
    fns = r["fns"]
    live = [i for i, f in enumerate(fns) if not f["edited"]]
    mpath = base + ".parts-model.json"
    m = json.load(open(mpath)) if os.path.exists(mpath) else {}

    def save():
        json.dump(m, open(mpath, "w"))

    if "parts" not in m:
        got = js.claude("sonnet", PARTS + r["diff"], ledger, f"{t['task']} parts", cwd)
        m["parts"] = [p for p in got.get("parts", []) if isinstance(p, dict) and p.get("job")][:MAX_PARTS]
        save()
    parts = m["parts"]
    if not parts:
        raise RuntimeError("no parts")
    if "guesses" not in m:
        lang, style = js.lang_style(r)
        items = "\n".join(f"{k}. {p['job']}" for k, p in enumerate(parts, 1))
        got = js.claude("haiku", GUESS.format(lang=lang, style=style, n=js.GUESSES, items=items), ledger, f"{t['task']} guess", cwd)
        m["guesses"] = {str(k): [str(n) for n in (got.get("guesses", {}).get(str(k)) or [])][:js.GUESSES]
                        for k in range(1, len(parts) + 1)}
        save()
    live_set = set(live)
    name_idx = line_hint.Index([words(fns[i]["name"]) for i in live])
    body_idx = line_hint.Index([words(fns[i]["body"]) for i in live])

    def top(idx, q, n, ids):
        sc = idx.scores(q)
        return [ids[i] for i in sorted((i for i in sc if sc[i] > 0), key=lambda i: (-sc[i], i))][:n]

    code_legs, name_legs, pre_job = [], [], []
    for k, p in enumerate(parts, 1):
        q = line_hint.features(" ".join(map(str, p.get("code_words") or [])))
        sc = r["bm"].scores(q)
        code_legs.append([i for i in sorted((i for i in sc if sc[i] > 0 and i in live_set), key=lambda i: (-sc[i], i))][:PER_LEG])
        name_legs.append(top(name_idx, [w for n in m["guesses"].get(str(k), []) for w in words(n)], PER_LEG, live))
        pre_job.append(top(body_idx, words(p["job"]), PER_LEG, live))
    # functions to summarise: code and name legs first, then body matches of the job sentence, at most 300 per task
    to_sum = js.interleave([a + b for a, b in zip(code_legs, name_legs)] + [], SUMMARY_CAP)
    for i in js.interleave(pre_job, SUMMARY_CAP):
        if i not in to_sum and len(to_sum) < SUMMARY_CAP:
            to_sum.append(i)
    m.setdefault("summaries", {})
    reused = old_summaries(cache_js, t, fns)
    for i in to_sum:
        if str(i) not in m["summaries"] and i in reused:
            m["summaries"][str(i)] = reused[i]
    todo = [i for i in to_sum if str(i) not in m["summaries"]]
    batches = [todo[k:k + js.SUMMARY_BATCH] for k in range(0, len(todo), js.SUMMARY_BATCH)]

    def summarize(batch):
        text = "\n\n".join(f"id {i}: {fns[i]['name']}\n```\n{fns[i]['body']}\n```" for i in batch)
        got = js.claude("haiku", js.SUMMARIZE.format(functions=text), ledger, f"{t['task']} sum", cwd)
        return {str(k): str(v) for k, v in (got.get("summaries") or {}).items() if str(k).isdigit()}

    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        for got in ex.map(summarize, batches):
            m["summaries"].update(got)
    save()
    summed = [i for i in to_sum if str(i) in m["summaries"]]
    sum_idx = line_hint.Index([words(m["summaries"][str(i)]) for i in summed])
    pools = []
    for k, p in enumerate(parts):
        job_leg = top(sum_idx, words(p["job"]), PER_LEG, summed)
        pool = []
        for i in code_legs[k] + name_legs[k] + job_leg:
            if i not in pool:
                pool.append(i)
        pools.append(pool)
    if "picks" not in m:
        m["picks"] = {}
        for b0 in range(0, len(parts), PICK_BATCH):
            chunk = []
            for k in range(b0, min(b0 + PICK_BATCH, len(parts))):
                p = parts[k]
                lines = "\n".join(f"  {j}. {fns[i]['name']}({fns[i]['sig']}) - {m['summaries'].get(str(i), fns[i]['doc'] or '(no summary)')}"
                                  for j, i in enumerate(pools[k], 1))
                chunk.append(f"Part {k + 1}: {p['job']}\nCode:\n```\n{part_code(r, p)}\n```\nCandidates:\n{lines}")
            got = js.claude("haiku", PICK.format(parts="\n\n".join(chunk)), ledger, f"{t['task']} pick", cwd)
            for k in range(b0, min(b0 + PICK_BATCH, len(parts))):
                ids = []
                for v in (got.get("picks", {}).get(str(k + 1)) or [])[:PICKS]:
                    try:
                        v = int(v) - 1
                    except (TypeError, ValueError):
                        continue
                    if 0 <= v < len(pools[k]) and pools[k][v] not in ids:
                        ids.append(pools[k][v])
                m["picks"][str(k + 1)] = ids
        save()
    final = js.interleave([m["picks"].get(str(k), []) for k in range(1, len(parts) + 1)], LIST_CAP)
    xs = set(t["x"])
    rank = next((n for n, i in enumerate(final, 1) if fns[i]["name"] in xs), None)
    in_pool = any(fns[i]["name"] in xs for pool in pools for i in pool)
    legs = {leg: int(any(fns[i]["name"] in xs for lst in L for i in lst))
            for leg, L in (("code", code_legs), ("name", name_legs))}
    return {"p_parts": len(parts), "p_found": int(rank is not None), "p_rank": rank or "", "p_size": len(final),
            "p_x_in_pool": int(in_pool), "p_x_code_leg": legs["code"], "p_x_name_leg": legs["name"],
            "p_x_summarized": int(any(fns[i]["name"] in xs for i in summed))}


def run_i(t, r, threshold):
    xs = set(t["x"])
    listed = sorted((x for x in r["i_rows"] if x["eligible"] and x["score"] >= threshold),
                    key=lambda x: (-x["score"], x["path"], x["start"]))[:LIST_CAP]
    rank = next((n for n, x in enumerate(listed, 1) if x["name"] in xs), None)
    xr = sorted((x for x in r["i_rows"] if x["name"] in xs), key=lambda x: -x["score"])
    xi = r["x_info"]
    return {"i_found": int(rank is not None), "i_rank": rank or "", "i_size": len(listed),
            "i_x_score": xr[0]["score"] if xr else "", "i_x_eligible": int(any(x["eligible"] for x in xr)),
            "i_x_body_lines": ";".join(str(h["helper"][2]) for h in xi if h["helper"]),
            "i_x_tokens": ";".join(str(h["helper"][1]) for h in xi if h["helper"]),
            "i_x_edited": int(bool(xi) and all(h["edited"] for h in xi))}


KEYS = ["task", "x", "x_defined", "p_parts", "p_x_code_leg", "p_x_name_leg", "p_x_summarized", "p_x_in_pool", "p_found",
        "p_rank", "p_size", "i_x_edited", "i_x_eligible", "i_x_body_lines", "i_x_tokens", "i_x_score", "i_found", "i_rank",
        "i_size", "union_pi", "line_hint_found", "union_with_line_hint", "o_never_saw_x", "cost", "status", "error"]


def run(which, cache, out, threshold, cache_js):
    ledger = js.Ledger(os.path.join(cache, f"ledger-{which}.jsonl"))
    cwd = os.path.join(cache, "empty")
    os.makedirs(cwd, exist_ok=True)
    rows = []
    for t in js.tasks(which):
        before = ledger.spent
        row = {"task": t["task"], "x": ";".join(t["x"])}
        try:
            r = pickle.load(gzip.open(js.cache_path(cache, t) + ".parts.pkl.gz", "rb"))
            row["x_defined"] = len(r["x_info"])
            row.update(run_i(t, r, threshold))
            row.update(run_p(t, r, cache, ledger, cwd, cache_js))
            lh = int(any(n in t["x"] for top5 in r["baseline_top5"] for n in top5))
            row.update(union_pi=int(row["p_found"] or row["i_found"]), line_hint_found=lh,
                       union_with_line_hint=int(row["p_found"] or row["i_found"] or lh),
                       o_never_saw_x=int(t["task"] in js.O_NEVER_SAW_X), status="ok")
        except SystemExit:
            raise
        except Exception as err:  # recorded per task
            row.update(status="error", error=str(err)[:200])
        row["cost"] = round(ledger.spent - before, 4)
        rows.append(row)
        print({k: row.get(k) for k in ("task", "p_x_in_pool", "p_found", "p_rank", "p_size", "i_x_eligible", "i_x_score",
                                        "i_found", "i_size", "cost", "status", "error")}, flush=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, KEYS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    ok = [r for r in rows if r["status"] == "ok"]
    med = lambda k: statistics.median([r[k] for r in ok]) if ok else ""
    print("P", sum(r["p_found"] for r in ok), "I", sum(r["i_found"] for r in ok), "of", len(rows),
          "| union", sum(r["union_pi"] for r in ok), "with line_hint", sum(r["union_with_line_hint"] for r in ok),
          "| P pool", sum(r["p_x_in_pool"] for r in ok), "| median size P", med("p_size"), "I", med("i_size"),
          "| never-saw-X union", sum(r["union_pi"] for r in ok if r["o_never_saw_x"]), f"| spent ${ledger.spent:.2f}")


if __name__ == "__main__":
    if sys.argv[1] == "prep":
        prep(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        th = float(sys.argv[5]) if len(sys.argv) > 5 else I_THRESHOLD
        run(sys.argv[2], sys.argv[3], sys.argv[4], th, os.environ.get("JS_CACHE", ""))
