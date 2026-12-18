"""Pick the 50 items of CHECK.md from check-pool.csv. Deterministic (seed 20261218).

Usage: python3 check_pick.py [--retry]   writes check-items.csv (or check-items-retry.csv)
"""

from __future__ import annotations

import csv
import hashlib
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Name hashes of the two scopes that are not functions (CHECK.md, Amendment 1).
NOT_FUNCTIONS = {hashlib.sha1(scope.encode()).hexdigest()[:10] for scope in ("<file>", "<top>")}
SEED = 20261218
PER_REPO = 2
WANTED = {"introduced": 20, "fixed": 10, "deleted": 10, "control-introduced": 5, "control-fixed": 5}
# `via` and `at_*`: how the tool found the function at H and where (retry, Amendment 2); the
# prompt shows that function. Empty in the first check's items.
FIELDS = ["item", "repo", "sha", "head", "path", "rule", "line", "start", "end", "claim", "via", "at_path", "at_start", "at_end"]


def kind_of(row: dict) -> str | None:
    """The kind an item of the pool can serve as; marks inside functions and single marks only,
    so a claim is about one thing. A mark that lives on in another function (`elsewhere`) is
    neither fixed nor deleted and serves as no item."""
    if row["fn"] in NOT_FUNCTIONS:
        return None
    if row["source"] == "kept":
        return "control-introduced"
    if row["moved"] == "1" or row["read"] != "1" or row["count"] != "1" or row["before"] != "0":
        return None
    for state, kind in (("fixed", "fixed"), ("deleted", "deleted"), ("remains", "remains")):
        if row[state] == "1":
            return kind
    return None


def take(rows: list[dict], n: int, used: set[tuple]) -> list[dict]:
    """Up to n rows, rules in turn, at most PER_REPO from one repository, none used before."""
    by_rule: dict[str, list[dict]] = {}
    for row in rows:
        by_rule.setdefault(row["rule"], []).append(row)
    picked: list[dict] = []
    per_repo: dict[str, int] = {}
    while len(picked) < n and any(by_rule.values()):
        for rule in sorted(by_rule):
            while by_rule[rule]:
                row = by_rule[rule].pop()
                key = (row["repo"], row["sha"], row["path"], row["rule"], row["fn"])
                if key in used or per_repo.get(row["repo"], 0) >= PER_REPO:
                    continue
                used.add(key)
                per_repo[row["repo"]] = per_repo.get(row["repo"], 0) + 1
                picked.append(row)
                break
            if len(picked) == n:
                break
    return picked


def main(argv: list[str]) -> None:
    suffix = "-retry" if "--retry" in argv else ""
    with open(HERE / f"check-pool{suffix}.csv", newline="") as handle:
        pool = list(csv.DictReader(handle))
    random.Random(SEED).shuffle(pool)
    kinds: dict[str, list[dict]] = {}
    for row in pool:
        kinds.setdefault(kind_of(row) or "", []).append(row)
    used: set[tuple] = set()
    # The tool's "introduced" claim is read on marks of any later state; controls claim "fixed"
    # for marks that remain.
    sources = {"fixed": kinds.get("fixed", []), "deleted": kinds.get("deleted", []), "control-fixed": kinds.get("remains", []),
               "control-introduced": kinds.get("control-introduced", []),
               "introduced": kinds.get("remains", []) + kinds.get("fixed", []) + kinds.get("deleted", [])}
    items: list[dict] = []
    for kind in ("fixed", "deleted", "control-fixed", "control-introduced", "introduced"):
        if kind == "introduced":
            random.Random(SEED + 1).shuffle(sources[kind])
        picked = take(list(sources[kind]), WANTED[kind], used)
        print(kind, len(picked), "of", WANTED[kind], "candidates", len(sources[kind]))
        items.extend({**row, "kind": kind, "claim": kind.replace("control-", "")} for row in picked)
    random.Random(SEED + 2).shuffle(items)
    with open(HERE / f"check-items{suffix}.csv", "w", newline="") as shown, open(HERE / f"check-key{suffix}.csv", "w", newline="") as key:
        writer = csv.DictWriter(shown, FIELDS, extrasaction="ignore")
        writer.writeheader()
        keys = csv.writer(key)
        keys.writerow(["item", "kind"])
        for number, row in enumerate(items, 1):
            writer.writerow({**row, "item": number})
            keys.writerow([number, row["kind"]])


if __name__ == "__main__":
    main(sys.argv[1:])
