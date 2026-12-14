"""R2 sample: which documents are classified. Writes r2-docs.csv.

Usage: python3 r2_sample.py WORK_DIR (the R1 clones). Seed 20261214; rules in
PREREGISTRATION-R2-R3A.md.
"""
import csv
import hashlib
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261214
PER_GROUP = 150
MAX_AGENT_FILES = 25
POLICY_CLASSES = ("contributing", "style_guide", "ai_policy")


def blob(clone_dir, path):
    done = subprocess.run(["git", "-C", str(clone_dir), "cat-file", "-p", f"HEAD:{path}"],
                          capture_output=True, timeout=300, check=False)
    return done.stdout if done.returncode == 0 else None


def wanted(row):
    if row["scope"] != "root":
        return False
    return row["kind"] == "agent" or row["class"] in POLICY_CLASSES


def groups(files, sample):
    by_repo = {}
    for row in files:
        if row["repo"] in sample and wanted(row):
            by_repo.setdefault(row["repo"], []).append(row)
    with_agent = sorted(repo for repo, rows in by_repo.items() if any(r["kind"] == "agent" for r in rows))
    policy_only = sorted(repo for repo, rows in by_repo.items() if all(r["kind"] == "policy" for r in rows))
    rng = random.Random(SEED)
    group_a = sorted(rng.sample(with_agent, min(PER_GROUP, len(with_agent))))
    group_p = sorted(rng.sample(policy_only, min(PER_GROUP, len(policy_only))))
    return by_repo, group_a, group_p


def documents(repo, group, rows, commit, clone_dir):
    agents = sorted((r for r in rows if r["kind"] == "agent"), key=lambda r: r["path"])[:MAX_AGENT_FILES]
    policies = sorted((r for r in rows if r["kind"] == "policy"), key=lambda r: r["path"])
    seen = {}
    for row in agents + policies:
        fetch_path = row["symlink_target"] or row["path"]
        data = blob(clone_dir, fetch_path)
        if data is None or not data.strip():
            continue
        digest = hashlib.sha256(data).hexdigest()
        yield {"repo": repo, "group": group, "path": row["path"], "fetch_path": fetch_path, "kind": row["kind"],
               "class": row["class"], "commit": commit, "sha256": digest, "bytes": len(data),
               "duplicate_of": seen.get(digest, "")}
        seen.setdefault(digest, row["path"])


def main():
    work_dir = Path(sys.argv[1])
    sample = {r["repo"] for r in csv.DictReader((HERE / "r1-repos.csv").open()) if r["in_sample"] == "1"}
    commits = {r["repo"]: r["commit"] for r in csv.DictReader((HERE / "r1-commits.csv").open())}
    files = list(csv.DictReader((HERE / "r1-files.csv").open()))
    by_repo, group_a, group_p = groups(files, sample)
    out_rows = []
    for group, repos in (("A", group_a), ("P", group_p)):
        for repo in repos:
            clone_dir = work_dir / "clones" / repo.replace("/", "__")
            out_rows.extend(documents(repo, group, by_repo[repo], commits[repo], clone_dir))
    fields = ["doc_id", "repo", "group", "path", "fetch_path", "kind", "class", "commit", "sha256", "bytes", "duplicate_of"]
    with (HERE / "r2-docs.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        for index, row in enumerate(out_rows, 1):
            writer.writerow({"doc_id": f"d{index:04d}", **row})
    unique = [r for r in out_rows if not r["duplicate_of"]]
    print(len(group_a), "A and", len(group_p), "P repositories;", len(out_rows), "documents,", len(unique), "unique,",
          sum(r["bytes"] for r in unique), "bytes")


if __name__ == "__main__":
    main()
