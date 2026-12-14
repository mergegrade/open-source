"""R4b step 1: when did each mapped rule enter a document, and which patterns do the documents mention.

Usage: python3 r4b_dates.py WORK_DIR. Uses the R1 clones (deepened to 2025-01-01 without blobs).
Writes r4b-dates.csv (rule, repo, date, commit, note) and r4b-mentions.csv (repo, pattern, mentioned).
"""
import csv
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from r1_dates import deepen, git
from r2_classify import normalize

HERE = Path(__file__).resolve().parent


def read_csv(name):
    return list(csv.DictReader((HERE / name).open()))


def rule_line(quote, text):
    """The document line that carries the quoted rule, as it is written, or None."""
    start = normalize(quote.rstrip(".… "))[:40]
    for line in text.splitlines():
        if start and start in normalize(line):
            return line.strip()[:200]
    for line in text.splitlines():
        cleaned = normalize(line)
        if len(cleaned) >= 20 and cleaned in normalize(quote):
            return line.strip()[:200]
    return None


def first_commit(clone_dir, needle, paths):
    out = git(clone_dir, "log", f"-S{needle}", "--format=%H %cI", "--", *paths).stdout.decode().strip().splitlines()
    if not out:
        return None
    commit, when = out[-1].split(" ", 1)
    return commit, when[:10]


def mentions(texts, patterns):
    joined = "\n".join(texts)
    return {p["pattern"]: int(bool(p["mention"] and re.search(p["mention"], joined, re.I))) for p in patterns}


def process(repo, rules, docs, quotes, patterns, work_dir):
    clone_dir = work_dir / "clones" / repo.replace("/", "__")
    try:
        dated = deepen(repo, clone_dir)
    except Exception:  # a timeout or a missing clone: the repository is reported as unknown
        dated = None
    if dated is None:
        return [{"rule": r["rule"], "repo": repo, "date": "", "commit": "", "note": "unknown"} for r in rules], None
    shallow_file = dated / ".git" / "shallow"
    boundary = set(shallow_file.read_text().split()) if shallow_file.exists() else set()
    repo_docs = [d for d in docs if d["repo"] == repo]
    paths = sorted({d["fetch_path"] for d in repo_docs} | {d["path"] for d in repo_docs})
    texts = {}
    for doc in repo_docs:
        shown = git(dated, "show", f"{doc['commit']}:{doc['fetch_path']}")
        if shown.returncode != 0:
            shown = git(dated, "show", f"HEAD:{doc['fetch_path']}")
        texts[doc["doc_id"]] = shown.stdout.decode("utf-8", "replace") if shown.returncode == 0 else ""
    rows = []
    for rule in rules:
        row = {"rule": rule["rule"], "repo": repo, "date": "", "commit": "", "note": ""}
        needle = rule_line(quotes[int(rule["rule"])], texts.get(rule["doc_id"], ""))
        found = first_commit(dated, needle, paths) if needle else None
        if needle is None:
            row["note"] = "no_line"
        elif found is None:
            row["note"] = "unknown"
        else:
            row["commit"], row["date"] = found
            row["note"] = "before_2025" if found[0] in boundary else ""
        rows.append(row)
    return rows, mentions(texts.values(), patterns)


def main():
    work_dir = Path(sys.argv[1])
    rules = [r for r in read_csv("r4b-rules.csv") if r["pattern"] or r["file_length_limit"]]
    docs = [d for d in read_csv("r2-docs.csv")]
    patterns = read_csv("r4b-patterns.csv")
    quotes = {line: json.loads(text)["quote"] for line, text in enumerate((HERE / "r2-rules.jsonl").open(), 1)}
    by_repo = {}
    for rule in rules:
        by_repo.setdefault(rule["repo"], []).append(rule)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda item: (item[0], *process(item[0], item[1], docs, quotes, patterns, work_dir)),
                                sorted(by_repo.items())))
    with (HERE / "r4b-dates.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=["rule", "repo", "date", "commit", "note"])
        writer.writeheader()
        for _, rows, _ in results:
            writer.writerows(rows)
    with (HERE / "r4b-mentions.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["repo", "pattern", "mentioned"])
        for repo, _, found in results:
            writer.writerows([repo, name, flag] for name, flag in sorted((found or {}).items()))
    print(sum(1 for _, rows, _ in results for r in rows if r["date"] and not r["note"]), "rules dated in", len(results), "repositories")


if __name__ == "__main__":
    main()
