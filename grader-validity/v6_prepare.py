#!/usr/bin/env python3
"""V6 step 1 (V6-GCB-PREREGISTRATION.md): build the before and after versions of each run's reviewed file.

Before = the reviewed file at the task's start_sha (raw.githubusercontent.com). After = before with only
that file's hunks of the run's candidate patch applied (`git apply --include`). Runs whose patch deletes
or renames the reviewed file, or whose hunks do not apply, are recorded with that outcome and dropped
later. Sources and patches stay in the data folder outside the repository (upstream licences);
only v6-runs.csv (ids, outcome, line counts, hashes) is written here.

    python3 v6_prepare.py ~/Programming/goodcodebench-data
"""

import csv
import gzip
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "v6-runs.csv"
FIELDS = ["model_id", "task_id", "repo", "language", "lane", "category", "reviewed_file", "votes", "resolved",
          "outcome", "before_lines", "after_lines", "changed_lines", "before_sha256", "after_sha256"]


def fetch(repo: str, sha: str, path: str) -> str | None:
    url = f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(url, timeout=60) as res:
                return res.read().decode("utf-8")
        except urllib.error.HTTPError as err:
            if err.code == 404:
                return None
            if attempt == 3:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
        time.sleep(3 * attempt)
    return None


def file_section(patch: str, path: str) -> str | None:
    """The part of a git diff that touches `path` (old or new side), or None."""
    sections = re.split(r"(?m)^(?=diff --git )", patch)
    for section in sections:
        header = section.split("\n", 1)[0]
        if header.startswith("diff --git ") and (f" a/{path} " in header + " " or header.endswith(f" b/{path}")):
            return section
    return None


def changed_lines(section: str) -> int:
    return sum(1 for line in section.splitlines()
               if (line.startswith("+") and not line.startswith("+++")) or (line.startswith("-") and not line.startswith("---")))


def apply(before: str, path: str, section: str) -> str | None:
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(before, encoding="utf-8")
        (Path(tmp) / "x.patch").write_text(section if section.endswith("\n") else section + "\n", encoding="utf-8")
        proc = subprocess.run(["git", "apply", "--unsafe-paths", "--whitespace=nowarn", "x.patch"], cwd=tmp,
                              capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            return None
        return target.read_text(encoding="utf-8") if target.exists() else None


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def main() -> None:
    data = Path(sys.argv[1]).expanduser()
    rows = [json.loads(line) for line in gzip.open(data / "gate1_1269_runs.jsonl.gz", "rt")]
    before_dir, after_dir = data / "before", data / "after"
    cache: dict[tuple[str, str, str], str | None] = {}
    out = []
    for i, row in enumerate(rows):
        judges = row["judges"]
        votes = sum(1 for v in judges.values() if v.get("passed") is True)
        rec = {k: row.get(k) for k in ("model_id", "task_id", "repo", "language", "lane", "category", "reviewed_file")}
        rec.update(votes=votes, resolved=int(votes == 3))
        path, patch = row["reviewed_file"], row.get("candidate_patch")
        key = (row["repo"], row["start_sha"], path)
        if key not in cache:
            cache[key] = fetch(*key)
            if cache[key] is not None:
                target = before_dir / row["task_id"] / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(cache[key], encoding="utf-8")
        before = cache[key]
        if not patch:
            rec["outcome"] = "no_patch"
        elif before is None:
            rec["outcome"] = "before_missing"
        else:
            section = file_section(patch, path)
            if section is None:
                rec.update(outcome="file_untouched", after=before)
            elif re.search(r"(?m)^(deleted file mode|rename from|rename to)", section):
                rec["outcome"] = "deleted_or_renamed"
            else:
                after = apply(before, path, section)
                rec.update(outcome="ok" if after is not None else "apply_failed", after=after)
            rec["changed_lines"] = changed_lines(section) if section else 0
        if before is not None:
            rec.update(before_lines=len(before.splitlines()), before_sha256=sha(before))
        after = rec.pop("after", None)
        if after is not None:
            target = after_dir / row["model_id"] / row["task_id"] / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(after, encoding="utf-8")
            rec.update(after_lines=len(after.splitlines()), after_sha256=sha(after))
        out.append(rec)
        if i % 100 == 0:
            print(f"{i + 1}/{len(rows)}", flush=True)
    with OUT.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    counts: dict[str, int] = {}
    for rec in out:
        counts[rec["outcome"]] = counts.get(rec["outcome"], 0) + 1
    print(counts)


if __name__ == "__main__":
    main()
