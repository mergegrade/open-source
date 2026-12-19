"""Harness for the six-aids study (dedup/SIXAIDS-PREREGISTRATION.md, "Harness"), extending dedup_run_c.py (63e8971).

  python -E -s dedup/sixaids_run.py TASKS.jsonl AIDS_DIR OUT.jsonl WORK --split dev|eval --conds N,A,B,C,R,E,F
         [--ledger HAIKU_LEDGER.jsonl] [--only TASK ...]
  python -E -s dedup/sixaids_run.py --strip OUT.jsonl GIT_OUT.jsonl     # per-run numbers only, for git

- Claude Code headless (dedup_run.BASE_CMD with S0's read-only search permissions, dedup_run_c.SEARCH_CMD), Sonnet,
  fresh session per run, 20 minutes per run. The agent starts in a worktree at the task's base commit.
- Prompt: the task text, the aid's fixed sentence (none for N), then dedup_run.FOOTER; C adds its writing line to the
  footer. Aid files are copied under .agent-notes/, which the repository's info/exclude keeps out of the change.
- Conditions that apply to a task: N always; A when the task's notes contain X (a-precheck); B when helpers.md exists;
  C on chain tasks (run in base-date order, each starting from the previous C run's self.md); R and E when the task's
  repository has a story (e-precheck); F always.
- Condition order within a task: one draw per task over N,A,B,C,R,E,F in the task file's order (seed 20261221), so the
  order does not depend on which aids passed or which tasks are skipped.
- Stops: list-price spend (runs plus the Haiku ledger) at $250; evaluation refuses to start if development's mean cost
  per run is above $0.50.
OUT.jsonl keeps diffs and answers and stays on the Mac.
"""
import csv
import json
import os
import random
import shutil
import stat
import sys

import sixaids_lib as L
import sixaids_score

sys.path.insert(0, L.SLOP)
import dedup_run  # noqa: E402
import dedup_run_a  # noqa: E402
import dedup_run_c  # noqa: E402

ALL = ["N", "A", "B", "C", "R", "E", "F"]
dedup_run.TIMEOUT = 20 * 60
NOTE = "This repository keeps notes for coding agents in `{file}`. Read it before you start."
FILES = {"A": "reuse.md", "B": "helpers.md", "C": "self.md", "R": "lessons.md", "E": "lessons.md"}
C_WRITE = ("Before you finish, append to `.agent-notes/self.md` one line for each existing function you called and each "
           "helper you created: `- <what it does> -> path:name`.")
F_TEXT = ("Two commands show how an existing function is used: `mg-callers NAME` lists its call sites and `mg-tests NAME` "
          "lists the tests that call it. Use them before you change an existing function or decide not to reuse one.")
F_ALLOWED = ["Bash(mg-callers:*)", "Bash(mg-tests:*)"]
TEXT_FIELDS = ("diff", "result", "stderr", "prompt")


def csv_rows(path):
    return {r["task"]: r for r in csv.DictReader(open(path))} if os.path.exists(path) else {}


def orders(tasks):
    rng = random.Random(L.SEED)
    return {t["task"]: rng.sample(ALL, len(ALL)) for t in tasks}


def applicable(t, aids, pre, chain_ids):
    out = {"N", "F"}
    if pre["A"].get(t["task"], {}).get("a_has_x") == "1":
        out.add("A")
    if os.path.exists(os.path.join(aids, L.m3.re.sub(r"[^\w.-]", "_", t["task"]), L.NOTES_DIR, "helpers.md")):
        out.add("B")
    if t["task"] in chain_ids:
        out.add("C")
    if int(pre["E"].get(t["task"], {}).get("e_stories") or 0) > 0:
        out |= {"R", "E"}
    return out


def tool_bin(work):
    d = os.path.join(work, "mg-bin")
    os.makedirs(d, exist_ok=True)
    for name, sub in (("mg-callers", "callers"), ("mg-tests", "tests")):
        p = os.path.join(d, name)
        with open(p, "w") as fh:
            fh.write(f'#!/bin/sh\nexec "{sys.executable}" -E -s "{os.path.join(L.DEDUP, "mg_tools.py")}" {sub} "$@"\n')
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
    return d


def exclude_notes(repo_dir):
    p = os.path.join(repo_dir, ".git", "info", "exclude")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    have = open(p).read() if os.path.exists(p) else ""
    if f"/{L.NOTES_DIR}/" not in have:
        with open(p, "a") as fh:
            fh.write(f"\n/{L.NOTES_DIR}/\n")


def place_notes(cond, t, aids, wt, prev_self):
    """Copy the aid's files into the worktree; returns the file named in the sentence, or None."""
    src = os.path.join(aids, L.m3.re.sub(r"[^\w.-]", "_", t["task"]))
    dst = os.path.join(wt, L.NOTES_DIR)
    if cond == "A":
        os.makedirs(dst, exist_ok=True)
        shutil.copy(os.path.join(src, L.NOTES_DIR, "reuse.md"), dst)
    elif cond == "B":
        os.makedirs(dst, exist_ok=True)
        shutil.copy(os.path.join(src, L.NOTES_DIR, "helpers.md"), dst)
        shutil.copytree(os.path.join(src, L.NOTES_DIR, "helpers"), os.path.join(dst, "helpers"))
    elif cond in ("R", "E"):
        os.makedirs(dst, exist_ok=True)
        shutil.copy(os.path.join(src, f"lessons-{cond}.md"), os.path.join(dst, "lessons.md"))
    elif cond == "C":
        os.makedirs(dst, exist_ok=True)
        if prev_self and os.path.exists(prev_self):
            shutil.copy(prev_self, os.path.join(dst, "self.md"))
        else:
            return None
    else:
        return None
    return f"{L.NOTES_DIR}/{FILES[cond]}"


def prompt_for(cond, t, note_file):
    parts = [t["prompt_task"]]
    if note_file:
        parts.append(NOTE.format(file=note_file))
    if cond == "F":
        parts.append(F_TEXT)
    footer = dedup_run.FOOTER + (" " + C_WRITE if cond == "C" else "")
    return "\n\n".join(parts + [footer])


def run_agent(cond, wt, prompt, mg_bin):
    saved_cmd, saved_env = dedup_run.BASE_CMD, dedup_run.AGENT_ENV
    cmd = dedup_run_c.SEARCH_CMD
    env = dict(saved_env)
    if cond == "F":
        i = cmd.index("--disallowedTools")
        cmd = cmd[:i] + F_ALLOWED + cmd[i:]
        env["PATH"] = mg_bin + os.pathsep + env.get("PATH", "")
    dedup_run.BASE_CMD, dedup_run.AGENT_ENV = cmd, env
    try:
        return dedup_run.agent(wt, prompt)
    finally:
        dedup_run.BASE_CMD, dedup_run.AGENT_ENV = saved_cmd, saved_env


def spent(out, ledger):
    s = sum(json.loads(l).get("cost") or 0 for l in open(out)) if os.path.exists(out) else 0.0
    return s + (L.Ledger(ledger).spent if ledger else 0.0)


def strip(src, dst):
    with open(dst, "w") as fh:
        for l in open(src):
            r = json.loads(l)
            fh.write(json.dumps({k: v for k, v in r.items() if k not in TEXT_FIELDS}) + "\n")


def main():
    if sys.argv[1] == "--strip":
        return strip(sys.argv[2], sys.argv[3])
    tasks_path, aids, out, work = sys.argv[1:5]
    split = sys.argv[sys.argv.index("--split") + 1]
    conds = sys.argv[sys.argv.index("--conds") + 1].split(",")
    ledger = sys.argv[sys.argv.index("--ledger") + 1] if "--ledger" in sys.argv else None
    only = sys.argv[sys.argv.index("--only") + 1:] if "--only" in sys.argv else None
    assert set(conds) <= set(ALL) and "N" in conds
    os.makedirs(work, exist_ok=True)
    all_tasks = [json.loads(l) for l in open(tasks_path)]
    order = orders(all_tasks)
    tasks = [t for t in all_tasks if t["split"] == split and (not only or t["task"] in only)]
    if split == "eval":
        dev = [json.loads(l) for l in open(out.replace("eval", "dev"))] if os.path.exists(out.replace("eval", "dev")) else []
        per_run = sum(r.get("cost") or 0 for r in dev) / max(1, len(dev))
        if not dev or per_run > L.DEV_COST_PER_RUN:
            raise SystemExit(f"stop before evaluation: development cost per run ${per_run:.2f} (limit "
                             f"${L.DEV_COST_PER_RUN}), {len(dev)} development runs; ask the owner")
    pre = {"A": csv_rows(os.path.join(aids, "sixaids-a-precheck.csv")), "E": csv_rows(os.path.join(aids, "sixaids-e-precheck.csv"))}
    import sixaids_aids
    chain_of = {}
    for full, ids in sixaids_aids.chains(all_tasks).items():
        for k, tid in enumerate(ids):
            chain_of[tid] = ids[k - 1] if k else None
    done = {}
    if os.path.exists(out):
        for l in open(out):
            r = json.loads(l)
            if not r.get("is_error"):
                done[(r["task"], r["cond"])] = r
    mg_bin = tool_bin(work)
    by_repo = {}
    for t in tasks:
        by_repo.setdefault(t["repo"], []).append(t)
    for full, mine in by_repo.items():
        mine.sort(key=lambda t: t["base_date"])
        todo = [(t, c) for t in mine for c in order[t["task"]]
                if c in conds and c in applicable(t, aids, pre, chain_of) and (t["task"], c) not in done]
        if not todo:
            continue
        if L.ts.free_gb(work) < dedup_run.MIN_FREE_GB:
            print(f"STOP: free disk {L.ts.free_gb(work):.1f} GB", flush=True)
            break
        repo_dir = os.path.join(work, "repo-" + full.replace("/", "__"))
        try:
            dedup_run_a.fetch(full, repo_dir, sorted({t["base"] for t in mine}))
            exclude_notes(repo_dir)
            for t, cond in todo:
                if spent(out, ledger) >= L.STOP_USD:
                    print(f"STOP: list-price spend ${spent(out, ledger):.2f}", flush=True)
                    return
                wt = os.path.join(work, L.m3.re.sub(r"[^\w.-]", "_", f"{t['task']}-{cond}"))
                tt = {**t, "set": "M", "head": t["base"], "repo_dir": repo_dir}
                prev_self = None
                if cond == "C" and chain_of.get(t["task"]):
                    prev_self = os.path.join(aids, L.m3.re.sub(r"[^\w.-]", "_", chain_of[t["task"]]), "c-self.md")
                try:
                    dedup_run.setup(tt, wt)
                    note = place_notes(cond, t, aids, wt, prev_self)
                    prompt = prompt_for(cond, t, note)
                    res = run_agent(cond, wt, prompt, mg_bin)
                    row = {"task": t["task"], "split": split, "repo": full, "cond": cond, "model": dedup_run.MODEL,
                           "order": ",".join(c for c in order[t["task"]] if c in conds), "note_file": note,
                           "c_prev": chain_of.get(t["task"]) if cond == "C" else None,
                           "c_prev_self": bool(prev_self and os.path.exists(prev_self)) if cond == "C" else None,
                           "prompt": prompt, **res}
                    if not res["is_error"]:
                        row.update(sixaids_score.score(wt, t["base"], t, res.get("session_id")))
                    if cond == "C":
                        selfp = os.path.join(wt, L.NOTES_DIR, "self.md")
                        keep = os.path.join(aids, L.m3.re.sub(r"[^\w.-]", "_", t["task"]), "c-self.md")
                        if os.path.exists(selfp) and not os.path.islink(selfp):
                            shutil.copy(selfp, keep)
                        row["c_self_lines"] = sum(1 for l in open(keep) if l.strip()) if os.path.exists(keep) else 0
                except Exception as e:  # a harness failure is logged and left for a rerun
                    import traceback
                    traceback.print_exc()
                    row = {"task": t["task"], "split": split, "repo": full, "cond": cond, "is_error": True,
                           "harness_error": str(e)[:300], "cost": 0}
                finally:
                    dedup_run.teardown(tt, wt)
                with open(out, "a") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(f"{t['task']} {cond} err={row.get('is_error')} uses_x={row.get('uses_x')} "
                      f"opened_x={row.get('opened_x_file')} cost={row.get('cost')} secs={row.get('secs')}", flush=True)
        finally:
            shutil.rmtree(repo_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
