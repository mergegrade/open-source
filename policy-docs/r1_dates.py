"""R1 secondary: the date each root agent instruction file was first added (since 2025).

Usage: python3 r1_dates.py WORK_DIR. Deepens each clone to 2025-01-01 without blobs and
writes r1-dates.csv. An add at the shallow boundary is noted as before_2025.
"""
import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SINCE = "2025-01-01"


def git(repo_dir, *args, timeout=900):
    return subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, timeout=timeout, check=False)


def deepen(repo, clone_dir):
    done = git(clone_dir, "fetch", "-q", f"--shallow-since={SINCE}", "--filter=blob:none", "origin")
    if done.returncode == 0:
        return clone_dir
    fresh = clone_dir.with_name(clone_dir.name + "__dated")
    subprocess.run(["rm", "-rf", str(fresh)], check=False)
    again = subprocess.run(
        ["git", "clone", "-q", f"--shallow-since={SINCE}", "--filter=blob:none", "--no-checkout", "--single-branch",
         f"https://github.com/{repo}.git", str(fresh)], capture_output=True, timeout=1800, check=False)
    return fresh if again.returncode == 0 else None


def first_added(repo, paths, work_dir):
    clone_dir = work_dir / "clones" / repo.replace("/", "__")
    try:
        dated = deepen(repo, clone_dir)
    except subprocess.TimeoutExpired:
        dated = None
    if dated is None:
        return [{"repo": repo, "path": p, "first_added": "", "note": "unknown"} for p in paths]
    shallow_file = dated / ".git" / "shallow"
    boundary = set(shallow_file.read_text().split()) if shallow_file.exists() else set()
    rows = []
    for path in paths:
        log = git(dated, "log", "--diff-filter=A", "--format=%H %cI", "--", path).stdout.decode().strip().splitlines()
        if not log:
            rows.append({"repo": repo, "path": path, "first_added": "", "note": "unknown"})
            continue
        commit, when = log[-1].split(" ", 1)
        rows.append({"repo": repo, "path": path, "first_added": when[:10], "note": "before_2025" if commit in boundary else ""})
    return rows


def main():
    work_dir = Path(sys.argv[1])
    sample = {r["repo"] for r in csv.DictReader((HERE / "r1-repos.csv").open()) if r["in_sample"] == "1"}
    by_repo = {}
    for f in csv.DictReader((HERE / "r1-files.csv").open()):
        if f["kind"] == "agent" and f["scope"] == "root" and f["repo"] in sample:
            by_repo.setdefault(f["repo"], []).append(f["path"])
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda item: first_added(item[0], item[1], work_dir), sorted(by_repo.items())))
    with (HERE / "r1-dates.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=["repo", "path", "first_added", "note"])
        writer.writeheader()
        for rows in results:
            writer.writerows(rows)
    print(sum(len(rows) for rows in results), "paths dated in", len(results), "repositories")


if __name__ == "__main__":
    main()
