"""H23 observational check (H23-PREREGISTRATION.md): new source files and the files beside them.

  python3 h23_collect.py CLONES_DIR     → h23-units.csv, h23-versions.jsonl

For every repository in REPOS (a clone under CLONES_DIR), new JS/TS source files added on the
default branch since SINCE are drawn in a seeded order until PER_REPO are kept. A unit is kept when
the file has MIN_LINES lines or more and its directory held MIN_NEIGHBOURS or more source files in
the parent commit. Each unit lists the new file, up to MAX_NEIGHBOURS neighbours (same directory,
parent commit) and as many placebo files (other directories of the same repository, parent commit).
Only paths and commit ids are written, never source text.
"""
import csv
import json
import random
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
SEED = 20261220
SINCE = "2026-01-01"
PER_REPO = 60
PER_COMMIT = 3
MIN_LINES = 30
MIN_NEIGHBOURS = 3
MAX_NEIGHBOURS = 10
REPOS = ["TanStack_query", "eslint_eslint", "excalidraw_excalidraw", "facebook_react", "honojs_hono", "mui_material-ui",
         "nestjs_nest", "prisma_prisma", "remix-run_react-router", "storybookjs_storybook", "sveltejs_svelte", "trpc_trpc",
         "vercel_next.js", "vitejs_vite", "vitest-dev_vitest", "vuejs_core", "withastro_astro"]
SOURCE = re.compile(r"\.(ts|tsx|js|jsx|mjs|cjs)$")
EXCLUDE = re.compile(
    r"(^|/)(test|tests|__tests__|__mocks__|fixtures?|__fixtures__|dist|build|vendor|node_modules|examples?|docs?|e2e|playground"
    r"|benchmarks?|stories|generated|__generated__|compiled)/|\.(test|spec|stories|d|min|config)\.[a-z]+$")
AGENT = re.compile(r"co-authored-by:.*(claude|copilot|cursor|codex|devin|gemini|aider|openhands|jules)|noreply@anthropic\.com|generated with \[?claude", re.I)


def git(repo, *args):
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, errors="replace", check=False)
    return done.stdout if done.returncode == 0 else None


def is_source(path):
    return bool(SOURCE.search(path)) and not EXCLUDE.search(path)


def parse_added(log):
    """[(sha, path)] from `git log --name-only --format=@%H` output."""
    added, sha = [], None
    for line in log.split("\n"):
        if line.startswith("@"):
            sha = line[1:]
        elif line.strip() and sha:
            added.append((sha, line))
    return added


def candidates(repo):
    log = git(repo, "log", "--first-parent", "--diff-merges=first-parent", f"--since={SINCE}", "--diff-filter=A", "--name-only", "--format=@%H")
    return sorted((sha, path) for sha, path in parse_added(log or "") if is_source(path))


def directory(path):
    parent = str(PurePosixPath(path).parent)
    return "" if parent == "." else parent


def neighbours_of(repo, parent, path):
    listing = git(repo, "ls-tree", "--name-only", parent, directory(path) + "/" if directory(path) else ".")
    if listing is None:
        return None
    return sorted(p for p in listing.split("\n") if p and p != path and is_source(p))


def all_sources(repo, parent, cache):
    if parent not in cache:
        cache.clear()  # consecutive units of one commit share it; keeping one tree bounds memory
        listing = git(repo, "ls-tree", "-r", "--name-only", parent) or ""
        cache[parent] = sorted(p for p in listing.split("\n") if p and is_source(p))
    return cache[parent]


def unit_for(repo, sha, path, rnd, cache):
    """The unit's versions, or None when the file or its directory does not qualify."""
    text = git(repo, "show", f"{sha}:{path}")
    parent = (git(repo, "rev-parse", "--verify", "--quiet", f"{sha}^") or "").strip()
    if text is None or not parent or text.count("\n") + 1 < MIN_LINES:
        return None
    near = neighbours_of(repo, parent, path)
    if near is None or len(near) < MIN_NEIGHBOURS:
        return None
    near = sorted(rnd.sample(near, min(MAX_NEIGHBOURS, len(near))))
    far = [p for p in all_sources(repo, parent, cache) if directory(p) != directory(path)]
    if len(far) < len(near):
        return None
    far = sorted(rnd.sample(far, len(near)))
    return ([{"role": "new", "rev": sha, "path": path}] + [{"role": "neighbour", "rev": parent, "path": p} for p in near]
            + [{"role": "placebo", "rev": parent, "path": p} for p in far])


def collect_repo(clones, name):
    repo = Path(clones) / name
    rnd = random.Random(f"{SEED}:{name}")
    drawn = candidates(repo)
    rnd.shuffle(drawn)
    kept, per_commit, cache = [], {}, {}
    for sha, path in drawn:
        if len(kept) == PER_REPO:
            break
        if per_commit.get(sha, 0) == PER_COMMIT:
            continue
        versions = unit_for(repo, sha, path, rnd, cache)
        if versions is None:
            continue
        per_commit[sha] = per_commit.get(sha, 0) + 1
        agent = int(bool(AGENT.search(git(repo, "log", "-1", "--format=%B", sha) or "")))
        kept.append({"repo": name, "sha": sha, "path": path, "agent": agent, "candidates": len(drawn), "versions": versions})
    return kept


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    units = [unit for name in REPOS for unit in collect_repo(sys.argv[1], name)]
    with (HERE / "h23-units.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["unit", "repo", "sha", "path", "agent", "neighbours", "candidates"])
        for i, unit in enumerate(units, 1):
            count = sum(v["role"] == "neighbour" for v in unit["versions"])
            writer.writerow([i, unit["repo"], unit["sha"], unit["path"], unit["agent"], count, unit["candidates"]])
    with (HERE / "h23-versions.jsonl").open("w") as out:
        for i, unit in enumerate(units, 1):
            for version in unit["versions"]:
                out.write(json.dumps({"unit": i, "repo": unit["repo"], **version}) + "\n")
    print(len(units), "units")


if __name__ == "__main__":
    main()
