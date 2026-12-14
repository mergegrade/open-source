"""R1 collector: clone each repository shallowly without blobs, list its tree, detect documents.

Usage: python3 r1_collect.py WORK_DIR [--target 600] [--repos FILE --out PREFIX]

Writes PREFIX-repos.csv, PREFIX-files.csv and PREFIX-paths.jsonl beside this script
(PREFIX defaults to r1). Document texts go to WORK_DIR/docs and are never committed.
"""
import argparse
import csv
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from r1_detect import classify

HERE = Path(__file__).resolve().parent
STALE_BEFORE = "2026-09-15"
MAX_TEXTS_PER_REPO = 40
MAX_BYTES = 300_000
BATCH = 48
AI_TERMS = re.compile(r"\b(AI|LLMs?|Copilot|ChatGPT|Claude|[Gg]enerative)\b")


def git(repo_dir, *args, timeout=180):
    return subprocess.run(
        ["git", "-C", str(repo_dir), *args], capture_output=True, timeout=timeout, check=False
    )


def clone(repo, clone_dir):
    if (clone_dir / ".git").exists():
        return True
    clone_dir.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        subprocess.run(["rm", "-rf", str(clone_dir)], check=False)
        done = subprocess.run(
            ["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout",
             f"https://github.com/{repo}.git", str(clone_dir)],
            capture_output=True, timeout=600, check=False,
        )
        if done.returncode == 0:
            return True
    return False


def list_tree(clone_dir):
    """Return {path: mode} for the head tree."""
    out = git(clone_dir, "ls-tree", "-r", "-z", "HEAD").stdout.decode("utf-8", "replace")
    tree = {}
    for entry in out.split("\0"):
        if not entry:
            continue
        meta, _, path = entry.partition("\t")
        tree[path] = meta.split(" ", 1)[0]
    return tree


def read_blob(clone_dir, path):
    done = git(clone_dir, "cat-file", "-p", f"HEAD:{path}")
    return done.stdout if done.returncode == 0 else None


def resolve_text(clone_dir, tree, path):
    """Return (bytes or None, symlink target or '') for a matched path."""
    data = read_blob(clone_dir, path)
    if data is None or tree[path] != "120000":
        return data, ""
    target = data.decode("utf-8", "replace").strip()
    parts = path.split("/")[:-1]
    for piece in target.split("/"):
        if piece == "..":
            parts = parts[:-1]
        elif piece not in ("", "."):
            parts.append(piece)
    resolved = "/".join(parts)
    if resolved not in tree or tree[resolved] == "120000":
        return None, target
    return read_blob(clone_dir, resolved), resolved


def file_rows(repo, clone_dir, tree, docs_dir):
    matched = []
    for path in sorted(tree):
        found = classify(path)
        if found and found[2] != "excluded":
            matched.append((path, *found))
    rows = []
    fetched = 0
    for path, kind, cls, scope in matched:
        row = {"repo": repo, "path": path, "kind": kind, "class": cls, "scope": scope,
               "mode": tree[path], "symlink_target": "", "bytes": "", "nonblank_lines": "", "names_ai": ""}
        if scope == "root" and fetched < MAX_TEXTS_PER_REPO:
            fetched += 1
            data, target = resolve_text(clone_dir, tree, path)
            row["symlink_target"] = target
            if data is not None:
                text = data[:MAX_BYTES].decode("utf-8", "replace")
                row["bytes"] = len(data)
                row["nonblank_lines"] = sum(1 for line in text.splitlines() if line.strip())
                if cls == "contributing":
                    row["names_ai"] = int(bool(AI_TERMS.search(text)))
                saved = docs_dir / repo.replace("/", "__") / path.replace("/", "__")
                saved.parent.mkdir(parents=True, exist_ok=True)
                saved.write_text(text)
        rows.append(row)
    return rows


def process(entry, work_dir):
    repo = entry["repo"]
    clone_dir = work_dir / "clones" / repo.replace("/", "__")
    base = {"order": entry["order"], "repo": repo, "language": entry["language"], "stars": entry["stars"]}
    try:
        if not clone(repo, clone_dir):
            return {**base, "status": "clone_failed", "head_date": "", "files": 0}, [], None
        head_date = git(clone_dir, "log", "-1", "--format=%cI").stdout.decode().strip()
        tree = list_tree(clone_dir)
        if not tree:
            return {**base, "status": "empty", "head_date": head_date, "files": 0}, [], None
        if head_date[:10] < STALE_BEFORE:
            return {**base, "status": "stale", "head_date": head_date, "files": len(tree)}, [], None
        rows = file_rows(repo, clone_dir, tree, work_dir / "docs")
        config_paths = sorted(p for p in tree if "/" not in p or p.startswith(".github/"))
        return ({**base, "status": "ok", "head_date": head_date, "files": len(tree)}, rows,
                {"repo": repo, "paths": config_paths})
    except subprocess.TimeoutExpired:
        return {**base, "status": "clone_failed", "head_date": "", "files": 0}, [], None


def run(entries, work_dir, target, prefix):
    repo_rows, file_out, path_out = [], [], []
    valid = 0
    for start in range(0, len(entries), BATCH):
        if valid >= target:
            break
        with ThreadPoolExecutor(6) as pool:
            results = list(pool.map(lambda e: process(e, work_dir), entries[start:start + BATCH]))
        for repo_row, rows, paths in results:
            if repo_row["status"] == "ok":
                valid += 1
                repo_row["in_sample"] = int(valid <= target)
            else:
                repo_row["in_sample"] = 0
            repo_rows.append(repo_row)
            if repo_row["in_sample"]:
                file_out.extend(rows)
                path_out.append(paths)
        print(f"processed {len(repo_rows)}, valid {valid}", file=sys.stderr, flush=True)
    write_csv(HERE / f"{prefix}-repos.csv", repo_rows)
    write_csv(HERE / f"{prefix}-files.csv", file_out,
              ["repo", "path", "kind", "class", "scope", "mode", "symlink_target", "bytes", "nonblank_lines", "names_ai"])
    with (HERE / f"{prefix}-paths.jsonl").open("w") as out:
        for item in path_out:
            out.write(json.dumps(item) + "\n")


def write_csv(path, rows, fields=None):
    fields = fields or list(rows[0].keys())
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("work_dir", type=Path)
    parser.add_argument("--target", type=int, default=600)
    parser.add_argument("--repos", type=Path, help="one owner/name per line, instead of r1-order.csv")
    parser.add_argument("--out", default="r1")
    args = parser.parse_args()
    if args.repos:
        names = [line.strip() for line in args.repos.read_text().splitlines() if line.strip()]
        entries = [{"order": i, "repo": name, "language": "", "stars": ""} for i, name in enumerate(names, 1)]
        target = len(entries)
    else:
        entries = list(csv.DictReader((HERE / "r1-order.csv").open()))
        target = args.target
    run(entries, args.work_dir, target, args.out)


if __name__ == "__main__":
    main()
