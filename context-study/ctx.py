#!/usr/bin/env python3
"""Runner for the context-size study. Python 3.9 or later, macOS or Linux. Nothing here deletes files.

usage: ctx.py setup | slot <slot> | fill <slot> | probe <slot> | run <id> <task> <slot> | lane <plan.csv> <slot> | spent
env:   REPO  a mergegrade-app clone      WROOT  parent folder of the worktrees (neutral name)
       LOGS  output folder, outside WROOT      CAP  stop starting runs past this list-price spend (default 30)

A slot is one arm's worktree path. Its filler conversation lives at that path, because a session resumes only from
the folder it was made in; after a run the worktree is moved to LOGS/wt and a clean one is added at the same path.
"""
from __future__ import annotations

import csv, json, os, subprocess, sys, time, uuid

BASE = "b44c980"
MODEL = os.environ.get("MODEL", "claude-opus-5-5")
STUDY = os.path.dirname(os.path.abspath(__file__))
REPO, WROOT, LOGS = (os.environ.get(k, "") for k in ("REPO", "WROOT", "LOGS"))
CAP = float(os.environ.get("CAP", "30"))
SENTENCE = (
    "Before you finish, check the code you added against the functions the repo already has and list any that look like "
    "them. Deal with each real finding (reuse or generalize it), and check again until nothing real is left."
)
# slot -> (sentence in CLAUDE.md and AGENTS.md, filler kind, target tokens)
SLOTS = {
    "app-1": (False, "small", 0),
    "app-2": (True, "small", 0),
    "app-3": (False, "A", 300_000),
    "app-4": (True, "A", 300_000),
    "app-5": (False, "B", 300_000),
    "app-6": (True, "B", 300_000),
}
FILL_PROMPT = (
    "Read these files in full, then answer in at most five sentences: what is each one responsible for, and what would "
    "a new contributor find surprising? Read only these files and do not change anything.\n\n"
)
READ_TOOLS = ["Bash(ls:*)", "Bash(cat:*)", "Bash(grep:*)", "Bash(rg:*)", "Bash(find:*)", "Bash(sed -n:*)", "Bash(head:*)",
              "Bash(tail:*)", "Bash(wc:*)", "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)"]
RUN_TOOLS = ["Edit", "Write", "MultiEdit", "Read", "Grep", "Glob", "Bash(npm:*)", "Bash(npx:*)", "Bash(node:*)", *READ_TOOLS]
DENIED = ["Bash(git push:*)", "Bash(git commit:*)", "Bash(git checkout:*)", "Bash(git reset:*)", "Bash(git stash:*)", "Bash(gh:*)"]


def sh(*args: str, cwd: str | None = None) -> str:
    return subprocess.run(args, cwd=cwd, check=True, text=True, stdout=subprocess.PIPE).stdout.strip()


def load(path: str) -> dict:
    return json.load(open(path)) if os.path.exists(path) else {}


def save(path: str, value: dict) -> None:
    with open(path, "w") as f:
        json.dump(value, f, indent=1)


def events(path: str) -> list[dict]:
    out = []
    for line in open(path, errors="ignore"):
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def context_tokens(evs: list[dict], first: bool) -> int:
    """Input tokens of the first (or last) model request in a stream, cached ones included."""
    used = [e["message"]["usage"] for e in evs if e.get("type") == "assistant" and not e.get("parent_tool_use_id") and e["message"].get("usage")]
    if not used:
        return 0
    u = used[0 if first else -1]
    return sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))


def compacted(evs: list[dict]) -> bool:
    return any(e.get("type") == "system" and "compact" in str(e.get("subtype")) for e in evs)


def reported_cost(evs: list[dict]) -> float:
    return max((float(e.get("total_cost_usd") or 0) for e in evs if e.get("type") == "result"), default=0.0)


def filler_cost(logs: str, name: str) -> float:
    """A resumed session reports its cost since the session began, so a filler's total is its largest report."""
    return max((reported_cost(events(f"{logs}/{f}")) for f in os.listdir(logs) if f.startswith(f"fill-{name}-") and f.endswith(".stream.jsonl")), default=0.0)


def fork_cost(logs: str, stream: str) -> float:
    """What a fork itself cost: its report minus the filler it was forked from, whose slot is the folder it ran in."""
    evs = events(f"{logs}/{stream}")
    cwd = next((e["cwd"] for e in evs if e.get("type") == "system" and e.get("cwd")), "")
    return max(0.0, reported_cost(evs) - filler_cost(logs, os.path.basename(cwd)))


def spent() -> float:
    forks = [f for f in os.listdir(LOGS) if f.endswith(".stream.jsonl") and not f.startswith("fill-")]
    return round(sum(filler_cost(LOGS, name) for name in SLOTS) + sum(fork_cost(LOGS, f) for f in forks), 2)


def claude(prompt: str, cwd: str, out: str, tools: list[str], extra: list[str], env: dict[str, str], limit: int) -> int:
    cmd = ["claude", "-p", prompt, "--model", MODEL, "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
           "--setting-sources", "project", "--strict-mcp-config", "--allowedTools", *tools, "--disallowedTools", *DENIED, *extra]
    full = {**os.environ, "DISABLE_AUTO_COMPACT": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", **env}
    with open(out, "w") as o, open(out.replace(".stream.jsonl", ".err"), "w") as e:
        try:
            return subprocess.run(cmd, cwd=cwd, env=full, stdin=subprocess.DEVNULL, stdout=o, stderr=e, timeout=limit).returncode
        except subprocess.TimeoutExpired:
            return 124


def setup() -> None:
    nm = f"{WROOT}/.nm"
    os.makedirs(f"{nm}/checks", exist_ok=True)
    os.makedirs(f"{LOGS}/wt", exist_ok=True)
    for f in ("package.json", "package-lock.json"):
        open(f"{nm}/{f}", "w").write(sh("git", "-C", REPO, "show", f"{BASE}:{f}") + "\n")
    if not os.path.isdir(f"{nm}/node_modules"):
        sh("npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund", cwd=nm)
    for f in ("finish.sh", "twins.mjs"):
        open(f"{nm}/checks/{f}", "w").write(open(f"{STUDY}/tools/{f}").read())
    exclude = sh("git", "-C", REPO, "rev-parse", "--path-format=absolute", "--git-common-dir") + "/info/exclude"
    os.makedirs(os.path.dirname(exclude), exist_ok=True)
    known = open(exclude).read() if os.path.exists(exclude) else ""
    if "node_modules" not in known.splitlines():
        open(exclude, "a").write("\nnode_modules\n")


def add_worktree(path: str, commit: str) -> None:
    sh("git", "-C", REPO, "worktree", "add", "-q", "--detach", path, commit)
    os.symlink(f"{WROOT}/.nm/node_modules", f"{path}/node_modules")


def slot(name: str) -> str:
    """The slot's start commit, made once: b44c980 plus the sentence, or plus nothing under the same message."""
    state = load(f"{LOGS}/slots.json")
    path = f"{WROOT}/{name}"
    if name not in state:
        add_worktree(path, BASE)
        if SLOTS[name][0]:
            for f in ("CLAUDE.md", "AGENTS.md"):
                open(f"{path}/{f}", "a").write(f"\n{SENTENCE}\n")
        sh("git", "-c", "user.name=dev", "-c", "user.email=dev@example.com", "commit", "-qa", "--allow-empty", "--no-verify", "-m", "Update the agent guide", cwd=path)
        state = {**load(f"{LOGS}/slots.json"), name: sh("git", "rev-parse", "HEAD", cwd=path)}
        save(f"{LOGS}/slots.json", state)
    elif not os.path.isdir(path):
        add_worktree(path, state[name])
    return state[name]


def fill(name: str) -> None:
    """Builds the slot's filler conversation: real questions about real files, until the target size is reached."""
    slot(name)
    _, kind, target = SLOTS[name]
    path, record = f"{WROOT}/{name}", f"{LOGS}/fill-{name}.json"
    plan = json.loads(sh(sys.executable, f"{STUDY}/fills.py", path, kind))
    session, size, turns = str(uuid.uuid4()), 0, 0
    for i, batch in enumerate(plan["batches"]):
        out = f"{LOGS}/fill-{name}-{i:02d}.stream.jsonl"
        how = ["--resume", session] if i else ["--session-id", session]
        rc = claude(FILL_PROMPT + "\n".join(batch), path, out, ["Read", "Grep", "Glob", *READ_TOOLS], how, {}, 900)
        evs = events(out)
        size, turns = context_tokens(evs, first=False), i + 1
        print(f"{name} question {i} rc={rc} context={size} spent={spent()}", flush=True)
        if rc or compacted(evs):
            sys.exit(f"filler {name} failed at question {i} (rc={rc}, compacted={compacted(evs)})")
        session = next((e["session_id"] for e in reversed(evs) if e.get("type") == "result"), session)
        if target and size >= target:
            break
    dirty = sh("git", "status", "--porcelain", cwd=path)
    save(record, {"session": session, "tokens": size, "turns": turns, "target": target, "dirty": dirty})


def tree(path: str, prefix: str) -> str:
    env = {**os.environ, "GIT_INDEX_FILE": f"{prefix}.idx"}
    for args in (["read-tree", "HEAD"], ["add", "-A", "."]):
        subprocess.run(["git", *args], cwd=path, env=env, check=True)
    return subprocess.run(["git", "write-tree"], cwd=path, env=env, check=True, text=True, stdout=subprocess.PIPE).stdout.strip()


def grade(run: str, when: str, task: str, tree_id: str, start: str) -> dict:
    """Type check, tests, reuse score and detector findings of one kept tree, in a worktree of its own."""
    prefix, path = f"{LOGS}/{run}.{when}", f"{LOGS}/wt/{run}-{when}"
    commit = sh("git", "-c", "user.name=dev", "-c", "user.email=dev@example.com", "-C", REPO, "commit-tree", tree_id, "-p", start, "-m", run)
    add_worktree(path, commit)
    checks = {}
    for key, cmd in (("tsc", ["npm", "run", "-s", "typecheck"]), ("test", ["npx", "vitest", "run"])):
        checks[key] = subprocess.Popen(cmd, cwd=path, stdin=subprocess.DEVNULL, stdout=open(f"{prefix}.{key}.txt", "w"), stderr=subprocess.STDOUT)
    result = {key: check.wait() for key, check in checks.items()}
    result.update(json.loads(sh("node", f"{STUDY}/grade-ctx.mjs", task, path, start)))
    del result["wt"], result["task"]
    found = subprocess.run(["node", f"{STUDY}/tools/twins.mjs", path, "--base", start, "--src", r"^src/(?!.*\.test\.ts$).*\.ts$"], text=True, stdout=subprocess.PIPE).stdout
    result["findings"] = [line for line in found.splitlines() if not line.startswith("twins:")]
    open(f"{prefix}.diff", "w").write(sh("git", "diff", start, commit, cwd=path) + "\n")
    return result


def run(run_id: str, task: str, name: str) -> None:
    prefix, path = f"{LOGS}/{run_id}", f"{WROOT}/{name}"
    if os.path.exists(f"{prefix}.json"):
        return
    if spent() >= CAP:
        print(f"{run_id} not started: spend cap {CAP}", flush=True)
        return
    start, filler = slot(name), load(f"{LOGS}/fill-{name}.json")
    prompt = open(f"{STUDY}/tasks/{task}.md").read() + open(f"{STUDY}/tasks/common.md").read()
    hooks = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": f"bash '{WROOT}/.nm/checks/finish.sh'", "timeout": 120}]}]}}
    began = time.time()
    rc = claude(prompt, path, f"{prefix}.stream.jsonl", RUN_TOOLS,
                ["--resume", filler["session"], "--fork-session", "--settings", json.dumps(hooks)], {"FINISH_OUT": prefix}, 1800)
    secs = round(time.time() - began)
    evs = events(f"{prefix}.stream.jsonl")
    after = tree(path, f"{prefix}.after")
    before = open(f"{prefix}.before.tree").read().strip() if os.path.exists(f"{prefix}.before.tree") else None
    sh("git", "-C", REPO, "worktree", "move", path, f"{LOGS}/wt/{run_id}")
    slot(name)
    graded = {"after": grade(run_id, "after", task, after, start)}
    graded["before"] = graded["after"] if before == after else grade(run_id, "before", task, before, start) if before else None
    save(f"{prefix}.json", {
        "id": run_id, "task": task, "slot": name, "sentence": SLOTS[name][0], "fill": SLOTS[name][1], "rc": rc, "secs": secs,
        "start_tokens": context_tokens(evs, first=True), "compacted": compacted(evs),
        "hooks": open(f"{prefix}.hooks").read().split() if os.path.exists(f"{prefix}.hooks") else [],
        "cost": round(fork_cost(LOGS, f"{run_id}.stream.jsonl"), 4), **graded,
    })
    print(f"{run_id} {task} {name} rc={rc} secs={secs} before={(graded['before'] or {}).get('score')} after={graded['after']['score']} spent={spent()}", flush=True)


def probe(name: str) -> None:
    """Forks the filler and asks for the end of the project instructions: is the sentence still in the context?"""
    out = f"{LOGS}/probe-{name}.stream.jsonl"
    ask = "Without using any tool: quote word for word the last paragraph of the CLAUDE.md project instructions you were given."
    rc = claude(ask, f"{WROOT}/{name}", out, [], ["--resume", load(f"{LOGS}/fill-{name}.json")["session"], "--fork-session"], {}, 300)
    evs = events(out)
    answer = next((str(e.get("result")) for e in reversed(evs) if e.get("type") == "result"), "")
    print(json.dumps({"slot": name, "rc": rc, "tokens": context_tokens(evs, first=True), "compacted": compacted(evs),
                      "has_sentence": SENTENCE in answer, "answer": answer[:300]}), flush=True)


def lane(plan: str, name: str) -> None:
    for row in csv.DictReader(open(plan)):
        if row["slot"] == name:
            run(row["id"], row["task"], name)


if __name__ == "__main__":
    command, args = sys.argv[1], sys.argv[2:]
    if command == "spent":
        print(spent())
    else:
        {"setup": setup, "slot": slot, "fill": fill, "probe": probe, "run": run, "lane": lane}[command](*args)
