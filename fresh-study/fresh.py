#!/usr/bin/env python3
"""Fresh-eyes check, steps 0 and 1 (PREREGISTRATION.md): does a separate checker name the function a diff re-implements?

  fresh.py run   dev|eval one|split ROUND [--only TASK ...]
  fresh.py score dev|eval one|split ROUND
  fresh.py smoke REPO_DIR BASE DIFF_FILE NAME        one local diff, printed, not scored
  fresh.py spent

env: LOGS   output folder outside git (prompts, streams and diffs stay there)
     TASKS  commit-tasks.csv for dev; tasks.jsonl for eval       NRUNS  eval only: the N runs' jsonl files, ':'-joined
     CAP    list-price stop in USD (dev 22, eval 40 over everything in LOGS)

The checker works in a worktree at the commit BEFORE the change, so a search only finds code that already existed. It
sees the change as numbered pieces in its prompt, has Read, Grep and Glob inside that folder and nothing else, and is
never told the task, the expected function or who wrote the change. Python 3.9+, standard library only.
"""
from __future__ import annotations

import csv, json, os, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.abspath(os.environ.get("LOGS", "fresh-logs"))
MODEL = os.environ.get("MODEL", "sonnet")
CAPS = {"dev": 22.0, "eval": 40.0}
LIMIT_SECS, MIN_FREE_GB, REPOS_AT_ONCE = 900, 10, 3
PIECE_LINES, PIECES_PER_CHECKER, MAX_CHECKERS, MAX_FINDINGS, MAX_CHARS = 15, 4, 6, 5, 150_000
SOURCE = re.compile(r"\.(?:[cm]?[jt]sx?|py|java|go|rs|rb|kt|cs|php|vue|svelte)$")
NOT_SOURCE = re.compile(r"(^|/)(tests?|__tests__|spec|specs|e2e|fixtures|dist|build|node_modules|vendor)/|(\.|_)(test|spec)\.|(^|/)test_|\.d\.ts$")
GIT = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-c", "core.attributesFile=/dev/null"]
GIT_ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_TERMINAL_PROMPT": "0"}
LOCK = threading.Lock()


def git(d: str, *args: str) -> str:
    return subprocess.run([*GIT, *args], cwd=d, env=GIT_ENV, check=True, capture_output=True, text=True, errors="replace").stdout


# ---------------------------------------------------------------- tasks

def dev_tasks() -> list[dict]:
    """PRs whose maintainer said an existing function should be used; the change is base..commented."""
    rows = csv.DictReader(open(os.environ["TASKS"]))
    return [{"task": r["task"], "repo": r["repo"], "base": r["base"], "head": r["commented"], "x": r["x"], "x_path": None}
            for r in rows if r["status"] == "task"]


def eval_tasks() -> list[dict]:
    """The 41 tasks of twins-study Amendment 3: the N run changed code without using X; the change is N's diff."""
    n = {}
    for path in os.environ["NRUNS"].split(":"):
        for r in map(json.loads, open(path)):
            if r.get("cond") == "N" and not r.get("is_error"):
                n[r["task"]] = r
    out = []
    for t in map(json.loads, open(os.environ["TASKS"])):
        run = n.get(t["task"])
        if run and not run.get("uses_x") and (run.get("diff") or "").strip():
            out.append({"task": t["task"], "repo": t["repo"], "base": t["base"], "diff": run["diff"], "x": t["x"], "x_path": t["x_def_path"]})
    return out


def slug(name: str) -> str:
    return re.sub(r"[^\w.-]", "_", name)


# ---------------------------------------------------------------- the change, cut into pieces

def change_of(t: dict, wt: str) -> str:
    """The change as a diff with context, leaving the worktree at the base commit."""
    if t.get("head"):
        return git(wt, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "-U6", "-M", t["base"], t["head"])
    patch = f"{wt}.patch"
    with open(patch, "w") as f:
        f.write(t["diff"].rstrip("\n") + "\n")
    git(wt, "apply", "--index", "--unidiff-zero", "--whitespace=nowarn", patch)
    diff = git(wt, "diff", "--cached", "--no-ext-diff", "--no-textconv", "--no-color", "-U6", "-M", t["base"])
    git(wt, "reset", "-q", "--hard", t["base"])
    git(wt, "clean", "-fdq")
    return diff


def pieces_of(diff: str) -> list[dict]:
    """Runs of added source lines, cut to at most PIECE_LINES, at a blank line where there is one. Each keeps the hunk lines around it."""
    pieces, path, line, run, before = [], None, 0, [], []

    def close() -> None:
        nonlocal run
        while run:
            cut = len(run)
            if cut > PIECE_LINES:
                blanks = [i for i in range(5, PIECE_LINES) if not run[i][1].strip()]
                cut = blanks[-1] + 1 if blanks else PIECE_LINES
            part, run = run[:cut], run[cut:]
            if any(re.search(r"\w", text) for _, text in part):
                pieces.append({"path": path, "start": part[0][0], "end": part[-1][0], "code": [t for _, t in part], "before": list(before)})

    for raw in diff.split("\n"):
        if raw.startswith("+++ "):
            close()
            p = raw[6:].strip('"') if raw.startswith("+++ b/") else None
            path = p if p and SOURCE.search(p) and not NOT_SOURCE.search(p) else None
            before = []
        elif raw.startswith("diff --git") or raw.startswith("--- "):
            close()
            path = path if raw.startswith("--- ") else None
        elif raw.startswith("@@"):
            close()
            line, before = int(re.search(r"\+(\d+)", raw).group(1)), []
        elif path and raw.startswith("+"):
            run.append((line, raw[1:]))
            line += 1
        elif path and raw.startswith(" "):
            close()
            before = [*before[-5:], raw[1:]]
            line += 1
    close()
    return pieces


def show(pieces: list[dict]) -> tuple[str, int]:
    """The prompt's change section, and how many pieces did not fit in it."""
    out, size = [], 0
    for i, p in enumerate(pieces):
        ctx = "".join(f"  {c}\n" for c in p["before"])
        text = f"### Piece {i + 1}: {p['path']}:{p['start']}-{p['end']}\n{ctx}" + "".join(f"+ {c[:400]}\n" for c in p["code"])
        size += len(text)
        if size > MAX_CHARS:
            return "\n".join(out), len(pieces) - i
        out.append(text)
    return "\n".join(out), 0


def groups_of(pieces: list[dict], variant: str) -> list[list[dict]]:
    if variant == "one":
        return [pieces]
    n = max(1, min(MAX_CHECKERS, -(-len(pieces) // PIECES_PER_CHECKER)))
    size = -(-len(pieces) // n)
    return [pieces[i:i + size] for i in range(0, len(pieces), size)]


# ---------------------------------------------------------------- the checker and its evidence

def checker(prompt: str, wt: str, prefix: str) -> dict:
    cmd = ["claude", "-p", "--model", MODEL, "--output-format", "stream-json", "--verbose", "--setting-sources", "", "--strict-mcp-config",
           "--disable-slash-commands", "--tools", "Read", "Grep", "Glob", "--allowedTools", "Read(./**)", "Grep", "Glob"]
    began = time.time()
    with open(f"{prefix}.prompt.txt", "w") as f:
        f.write(prompt)
    with open(f"{prefix}.stream.jsonl", "w") as out, open(f"{prefix}.err", "w") as err:
        try:
            rc = subprocess.run(cmd, cwd=wt, input=prompt, text=True, stdout=out, stderr=err, timeout=LIMIT_SECS, env={**GIT_ENV, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}).returncode
        except subprocess.TimeoutExpired:
            rc = 124
    evs = []
    for raw in open(f"{prefix}.stream.jsonl", errors="replace"):
        try:
            evs.append(json.loads(raw))
        except ValueError:
            pass  # a cut last line after a timeout
    end = next((e for e in reversed(evs) if e.get("type") == "result"), {})
    uses = [c for e in evs if e.get("type") == "assistant" for c in e["message"].get("content", []) if c.get("type") == "tool_use"]
    root = os.path.realpath(wt)
    opened = {os.path.relpath(os.path.realpath(os.path.join(wt, u["input"].get("file_path", ""))), root) for u in uses if u["name"] == "Read"}
    answer = str(end.get("result") or "")
    found = parse(answer)
    return {"ok": rc == 0 and not end.get("is_error", True) and found is not None, "rc": rc, "cost": end.get("total_cost_usd") or 0.0,
            "secs": round(time.time() - began), "searches": sum(u["name"] != "Read" for u in uses), "opened": sorted(opened),
            "outside": sorted(o for o in opened if o.startswith("..")), "model": sorted((end.get("modelUsage") or {})), "found": found or []}


def parse(answer: str) -> list[dict] | None:
    """The findings in the last JSON block of the answer, or None when there is no readable one."""
    for block in reversed(re.findall(r"^[ \t]*```\w*[ \t]*\n(.*?)^[ \t]*```[ \t]*$", answer, re.S | re.M) or [answer]):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        rows = data.get("findings") if isinstance(data, dict) else None
        if isinstance(rows, list):
            return [r for r in rows if isinstance(r, dict)]
    return None


def defined(wt: str, path: str, name: str) -> bool:
    full = os.path.realpath(os.path.join(wt, path))
    if not full.startswith(os.path.realpath(wt) + os.sep) or not os.path.isfile(full):
        return False
    n = re.escape(name)
    rule = rf"\b(?:function\*?|def|class|const|let|var|func|fn|fun)\s+(?:\([^)]*\)\s*)?{n}\b|^[ \t]*(?:[\w<>\[\],.?]+[ \t]+)*{n}\s*(?:<[^>\n]*>)?\s*(?:\(|[=:])"
    return re.search(rule, open(full, errors="replace").read(), re.M) is not None


def reject(f: dict, wt: str, pieces: list[dict], opened: list[str]) -> str:
    """Why a finding is dropped, or '' when it stands. Mechanical only: no judgement about the match."""
    path, name = f["path"], f["name"]
    if not name or not defined(wt, path, name):
        return "not defined before the change"
    if path not in opened:
        return "file never opened"
    if not str(f.get("call") or "").strip():
        return "no call given"
    if not any(p["path"] == f["file"] and p["start"] <= f["end"] and f["start"] <= p["end"] for p in pieces):
        return "lines not in the change"
    return ""


def tidy(f: dict) -> dict:
    nums = [int(x) for x in re.findall(r"\d+", str(f.get("lines") or ""))] or [0]
    conf = f.get("confidence")
    return {"file": str(f.get("file") or "").removeprefix("./"), "start": nums[0], "end": nums[-1], "path": str(f.get("path") or "").removeprefix("./"),
            "name": re.split(r"[.#:]", str(f.get("function") or "").split("(")[0].strip())[-1], "call": f.get("call"),
            "difference": f.get("difference"), "confidence": conf if isinstance(conf, (int, float)) else 0}


def check(t: dict, wt: str, variant: str, prefix: str, template: str) -> dict:
    """Runs the checkers over one change and keeps at most MAX_FINDINGS findings that pass the filter."""
    pieces = pieces_of(change_of(t, wt))
    groups = [g for g in groups_of(pieces, variant) if g]

    def one(item: tuple[int, list[dict]]) -> dict:
        i, group = item
        text, cut = show(group)
        prompt = template.replace("{CHANGE}", text)
        first = checker(prompt, wt, f"{prefix}.{i}a")
        if first["ok"]:
            return {**first, "cut": cut}
        again = checker(prompt, wt, f"{prefix}.{i}b")
        if not again["ok"] and again["cost"] == 0 and again["rc"] != 124:  # login, usage limit or network, not a timeout: not a miss
            raise OSError(f"the checker never reached the model, see {prefix}.{i}b.stream.jsonl")
        return {**again, "cost": first["cost"] + again["cost"], "cut": cut, "repeated": True}

    with ThreadPoolExecutor(3) as pool:
        runs = list(pool.map(one, enumerate(groups)))
    best: dict[tuple[str, str], dict] = {}
    for r in runs:
        for f in map(tidy, r["found"]):
            f["dropped"] = reject(f, wt, pieces, r["opened"])
            old = best.get((f["path"], f["name"]))
            if old is None or (bool(old["dropped"]), -old["confidence"]) > (bool(f["dropped"]), -f["confidence"]):
                best[(f["path"], f["name"])] = f
    ranked = sorted(best.values(), key=lambda f: -f["confidence"])
    return {"task": t["task"], "x": t["x"], "x_path": t["x_path"], "pieces": len(pieces), "checkers": len(groups), "cut": sum(r["cut"] for r in runs),
            "failed": sum(not r["ok"] for r in runs), "outside": sum(len(r["outside"]) for r in runs), "cost": round(sum(r["cost"] for r in runs), 4),
            "secs": max((r["secs"] for r in runs), default=0), "searches": sum(r["searches"] for r in runs), "opened": sum(len(r["opened"]) for r in runs),
            "model": sorted({m for r in runs for m in r["model"]}), "kept": [f for f in ranked if not f["dropped"]][:MAX_FINDINGS],
            "dropped": [f for f in ranked if f["dropped"]], "x_opened": any(t["x_path"] in r["opened"] for r in runs) if t["x_path"] else None}


# ---------------------------------------------------------------- runs and scores

def rows(path: str) -> list[dict]:
    return [json.loads(line) for line in open(path)] if os.path.exists(path) else []


def spent() -> float:
    files = [f for f in os.listdir(LOGS) if f.startswith("out-")] if os.path.isdir(LOGS) else []
    return round(sum(r.get("cost") or 0 for f in files for r in rows(f"{LOGS}/{f}") if not r.get("copied")), 2)


def repo_lane(repo: str, tasks: list[dict], part: str, variant: str, rnd: str, out: str) -> None:
    d = f"{LOGS}/work/{slug(repo)}"
    cap = float(os.environ.get("CAP", CAPS[part]))
    template = open(f"{HERE}/prompts/{rnd}.txt").read()
    try:
        for t in tasks:
            if spent() >= cap or shutil.disk_usage(LOGS).free < MIN_FREE_GB * 1e9:
                print(f"{t['task']} not started: spend or disk limit", flush=True)
                return
            wt = f"{LOGS}/work/wt-{slug(t['task'])}"
            try:
                if not os.path.isdir(f"{d}/.git"):
                    os.makedirs(d)
                    git(d, "init", "-q")
                    git(d, "remote", "add", "origin", f"https://github.com/{repo}.git")
                for sha in filter(None, (t["base"], t.get("head"))):
                    git(d, "fetch", "-q", "--depth", "1", "--no-tags", "origin", sha)
                git(d, "worktree", "add", "-q", "--detach", wt, t["base"])
                row = check(t, wt, variant, f"{LOGS}/{part}-{variant}-{rnd}-{slug(t['task'])}", template)
            except (subprocess.CalledProcessError, OSError) as e:
                print(f"{t['task']} harness error, not recorded: {getattr(e, 'stderr', '') or e}"[:400], flush=True)
                continue
            finally:
                subprocess.run([*GIT, "worktree", "remove", "--force", wt], cwd=d, env=GIT_ENV, capture_output=True)
            with LOCK, open(out, "a") as f:
                f.write(json.dumps(row) + "\n")
            print(f"{t['task']} hit={hit(row)} kept={len(row['kept'])} dropped={len(row['dropped'])} failed={row['failed']} cost={row['cost']} secs={row['secs']} spent={spent()}", flush=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def hit(row: dict) -> int:
    """1 when a kept finding names X; the defining file must match too where the task records it (eval)."""
    return int(any(f["name"] == row["x"] and row["x_path"] in (None, f["path"]) for f in row["kept"]))


def run(part: str, variant: str, rnd: str, only: list[str]) -> None:
    os.makedirs(f"{LOGS}/work", exist_ok=True)
    out = f"{LOGS}/out-{part}-{variant}-{rnd}.jsonl"
    done = {r["task"] for r in rows(out)}
    if variant == "split":  # with a single group both variants are the same prompt, so its result is taken over
        for r in rows(f"{LOGS}/out-{part}-one-{rnd}.jsonl"):
            if r["pieces"] <= PIECES_PER_CHECKER and r["task"] not in done:
                with open(out, "a") as f:
                    f.write(json.dumps({**r, "copied": True}) + "\n")
                done.add(r["task"])
    lanes: dict[str, list[dict]] = {}
    for t in dev_tasks() if part == "dev" else eval_tasks():
        if t["task"] not in done and (not only or t["task"] in only):
            lanes.setdefault(t["repo"], []).append(t)
    with ThreadPoolExecutor(REPOS_AT_ONCE) as pool:
        for f in [pool.submit(repo_lane, repo, ts, part, variant, rnd, out) for repo, ts in lanes.items()]:
            f.result()
    score(part, variant, rnd)


def score(part: str, variant: str, rnd: str) -> None:
    got, total = rows(f"{LOGS}/out-{part}-{variant}-{rnd}.jsonl"), len(dev_tasks() if part == "dev" else eval_tasks())
    kept = sorted(len(r["kept"]) for r in got)
    hits, bar = sum(map(hit, got)), 16 if part == "dev" else 21
    for r in sorted(got, key=lambda r: r["task"]):
        why = [f["dropped"] for f in r["dropped"] if f["name"] == r["x"]]
        print("\t".join(map(str, (r["task"], hit(r), len(r["kept"]), len(r["dropped"]), r["pieces"], r["checkers"], r["failed"], r["cut"], r["searches"], r["opened"], r["x_opened"], r["cost"], why[0] if why else ""))))
    print(f"{part} {variant} {rnd}: hits {hits} of {total} (bar {bar}), rows {len(got)}, median findings {kept[len(kept) // 2] if kept else '-'}, "
          f"name-only hits {sum(any(f['name'] == r['x'] for f in r['kept']) for r in got)}, cost {sum(r['cost'] for r in got):.2f}, spent {spent()}, outside reads {sum(r['outside'] for r in got)}")


def smoke(repo: str, base: str, diff_file: str, name: str) -> None:
    os.makedirs(f"{LOGS}/work", exist_ok=True)
    rnd, wt = os.environ.get("ROUND", "r0"), f"{LOGS}/work/wt-smoke-{int(time.time())}"
    git(repo, "worktree", "add", "-q", "--detach", wt, base)
    try:
        t = {"task": "smoke", "base": base, "diff": open(diff_file).read(), "x": name, "x_path": None}
        row = check(t, wt, "one", f"{LOGS}/smoke-{name}-{rnd}", open(f"{HERE}/prompts/{rnd}.txt").read())
    finally:
        subprocess.run([*GIT, "worktree", "remove", "--force", wt], cwd=repo, env=GIT_ENV, capture_output=True)
    with open(f"{LOGS}/out-smoke.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps({"hit": hit(row), **{k: row[k] for k in ("pieces", "failed", "searches", "opened", "cost", "secs", "model")},
                      "kept": [f"{f['path']}:{f['name']}" for f in row["kept"]], "dropped": [f"{f['path']}:{f['name']} ({f['dropped']})" for f in row["dropped"]]}))


if __name__ == "__main__":
    command, args = sys.argv[1], sys.argv[2:]
    if command == "run":
        run(*args[:3], [a for a in args[3:] if a != "--only"])
    elif command == "score":
        score(*args)
    elif command == "smoke":
        smoke(*args)
    else:
        print(spent())
