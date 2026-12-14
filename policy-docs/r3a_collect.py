"""R3 A collector: read each sampled repository's workflows and config files, apply the rules.

Usage: python3 r3a_collect.py WORK_DIR. Uses the clones R1 made. Writes r3a-repos.csv,
r3a-evidence.csv and r1-commits.csv beside this script. Workflow texts stay in the clones.
"""
import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from r3a_detect import file_evidence, level_of, workflow_evidence

HERE = Path(__file__).resolve().parent
MAX_WORKFLOWS = 60


def git(repo_dir, *args):
    return subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, timeout=600, check=False)


def workflow_paths(paths):
    found = [p for p in paths if p.lower().startswith(".github/workflows/") and p.lower().endswith((".yml", ".yaml"))]
    return sorted(found)[:MAX_WORKFLOWS]


def process(repo, work_dir):
    clone_dir = work_dir / "clones" / repo.replace("/", "__")
    commit = git(clone_dir, "rev-parse", "HEAD").stdout.decode().strip()
    paths = git(clone_dir, "ls-tree", "-r", "--name-only", "-z", "HEAD").stdout.decode("utf-8", "replace").split("\0")
    paths = [p for p in paths if p]
    workflows = workflow_paths(paths)
    evidence = [{"repo": repo, "rule": rule, "source": path, "term": "(file)", "line": ""} for rule, path in file_evidence(paths)]
    read = 0
    if workflows:
        git(clone_dir, "checkout", "HEAD", "--", *workflows)
        for path in workflows:
            target = clone_dir / path
            if target.is_symlink() or not target.is_file():
                continue
            read += 1
            text = target.read_bytes()[:400_000].decode("utf-8", "replace")
            for rule, term, line in workflow_evidence(text):
                evidence.append({"repo": repo, "rule": rule, "source": path, "term": term, "line": line})
    rules = {e["rule"] for e in evidence}
    row = {"repo": repo, "commit": commit, "workflows": len(workflows), "workflows_read": read,
           "l1": int("1" in rules), "l2a": int("2a" in rules), "l2b": int("2b" in rules), "l3": int("3" in rules),
           "security": int("security" in rules), "level": level_of(rules), "level_no_coverage": level_of(rules, False)}
    return row, evidence


def main():
    work_dir = Path(sys.argv[1])
    repos = [r["repo"] for r in csv.DictReader((HERE / "r1-repos.csv").open()) if r["in_sample"] == "1"]
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda repo: process(repo, work_dir), repos))
    rows = [row for row, _ in results]
    with (HERE / "r3a-repos.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    with (HERE / "r3a-evidence.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=["repo", "rule", "source", "term", "line"])
        writer.writeheader()
        for _, evidence in results:
            writer.writerows(evidence)
    with (HERE / "r1-commits.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["repo", "commit"])
        writer.writerows([row["repo"], row["commit"]] for row in rows)
    print(len(rows), "repositories;", sum(row["workflows_read"] for row in rows), "workflow files read")


if __name__ == "__main__":
    main()
