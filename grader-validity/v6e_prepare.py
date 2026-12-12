#!/usr/bin/env python3
"""V6e step 1 (V6E-PREREGISTRATION.md): the before and after version of every file each run's patch touches.

For each Gate1 run with a patch, every `diff --git` section is classified (source or not, deleted,
generated, test), and for each kept source file the before version (the task's start_sha, from
raw.githubusercontent.com) and the after version (before with that section applied) are written to the
data folder. Only ids, paths, outcomes, line counts and hashes go to v6e-files.csv; no source is
written to the repository. Prints the request count and the files-per-run distribution, no scores.

    python3 v6e_prepare.py ~/Programming/goodcodebench-data
"""

import csv
import gzip
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from v6_prepare import fetch

HERE = Path(__file__).resolve().parent
OUT = HERE / "v6e-files.csv"
MAX_CHARS = 180_000  # the engine's file limit
FIELDS = ["model_id", "task_id", "path", "old_path", "status", "language_name", "route", "test", "reviewed",
          "outcome", "changed_lines", "before_lines", "after_lines", "before_sha256", "after_sha256"]

CODE_EXT = {"rs": "Rust", "go": "Go", "cs": "C#", "java": "Java", "kt": "Kotlin", "scala": "Scala", "swift": "Swift",
            "rb": "Ruby", "php": "PHP", "py": "Python", "c": "C", "h": "C++", "cc": "C++", "cpp": "C++", "cxx": "C++",
            "hh": "C++", "hpp": "C++", "ts": None, "tsx": None, "js": None, "jsx": None, "mjs": None, "cjs": None}
GENERATED_DIR = re.compile(r"(^|/)(dist|build|out|vendor|third_party|node_modules|generated)/")
GENERATED_NAME = re.compile(r"(\.min\.|\.bundle\.|\.pb\.go$|\.pb\.h$|\.pb\.cc$|_pb2\.py$|\.g\.cs$|\.Designer\.cs$|\.generated\.)")
GENERATED_LINE = 1000
TEST_DIR = re.compile(r"(^|/)(test|tests|spec|__tests__)/")
TEST_NAME = re.compile(r"(_test|\.test|Test|_spec|\.spec)")


def ext(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[-1] if "." in name else ""


def is_source(path: str) -> bool:
    return ext(path) in CODE_EXT and not path.endswith(".d.ts") and not path.endswith(".min.js")


def language_name(path: str) -> str | None:
    """The languageName sent with a file; None for the product path (TypeScript/JavaScript)."""
    return CODE_EXT[ext(path)]


def is_test(path: str) -> bool:
    return bool(TEST_DIR.search(path) or TEST_NAME.search(path.rsplit("/", 1)[-1]))


def sections(patch: str) -> list[str]:
    return [s for s in re.split(r"(?m)^(?=diff --git )", patch) if s.startswith("diff --git ")]


def section_info(section: str) -> dict:
    """Old and new path and status of one `diff --git` section, and its + and − lines."""
    lines = section.split("\n")
    m = re.match(r"^diff --git a/(.+) b/(.+)$", lines[0])
    old, new = (m.group(1), m.group(2)) if m else ("", "")
    status = "modified"
    symlink = bool(re.search(r"(?m)^(new file mode|new mode|old mode|deleted file mode) 120000", section))
    added, removed = [], []
    in_hunk = False
    for line in lines[1:]:
        if not in_hunk:
            if line.startswith("new file mode"):
                status = "added"
            elif line.startswith("deleted file mode"):
                status = "deleted"
            elif line.startswith("rename from "):
                old, status = line[len("rename from "):], "renamed"
            elif line.startswith("rename to "):
                new, status = line[len("rename to "):], "renamed"
            elif line.startswith("@@"):
                in_hunk = True
            continue
        if line.startswith("+"):
            added.append(line[1:])
        elif line.startswith("-"):
            removed.append(line[1:])
    return {"old": None if status == "added" else old, "new": None if status == "deleted" else new, "status": status,
            "added": added, "removed": removed, "symlink": symlink}


def is_generated(path: str, info: dict) -> bool:
    return bool(GENERATED_DIR.search(path) or GENERATED_NAME.search(path.rsplit("/", 1)[-1])
                or any(len(l) >= GENERATED_LINE for l in info["added"] + info["removed"]))


def apply_section(before: str | None, info: dict, section: str) -> str | None:
    """After text of one file: `before` (None for an added file) with its section applied."""
    with tempfile.TemporaryDirectory() as tmp:
        if before is not None:
            src = Path(tmp) / info["old"]
            src.parent.mkdir(parents=True, exist_ok=True)
            src.write_text(before, encoding="utf-8")
        (Path(tmp) / ".x.patch").write_text(section if section.endswith("\n") else section + "\n", encoding="utf-8")
        proc = subprocess.run(["git", "apply", "--whitespace=nowarn", ".x.patch"], cwd=tmp,
                              capture_output=True, text=True, check=False)
        target = Path(tmp) / info["new"]
        # A symlink (mode 120000) could point outside the folder: never read through one.
        if proc.returncode != 0 or target.is_symlink() or not target.exists() or not target.resolve().is_relative_to(Path(tmp).resolve()):
            return None
        return target.read_text(encoding="utf-8")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def safe_path(path: str | None) -> bool:
    """A repository-relative path that stays inside its folder: not absolute, no `..` part."""
    return path is None or (bool(path) and not path.startswith("/") and ".." not in path.split("/"))


def classify(path: str, info: dict) -> str | None:
    """Why a section is left out before any fetch, or None for a kept source file."""
    if not (safe_path(info["old"]) and safe_path(info["new"])) or info.get("symlink"):
        return "unsafe_path"
    if not is_source(path):
        return "not_source"
    if info["status"] == "deleted":
        return "deleted"
    if is_generated(path, info):
        return "generated"
    return None


def main() -> None:
    data = Path(sys.argv[1]).expanduser()
    out_dir = data / "v6e"
    rows = [json.loads(line) for line in gzip.open(data / "gate1_1269_runs.jsonl.gz", "rt")]
    cache: dict[tuple[str, str, str], str | None] = {}
    out = []
    for i, row in enumerate(rows):
        patch = row.get("candidate_patch")
        if not patch:
            continue
        for section in sections(patch):
            info = section_info(section)
            path = info["new"] or info["old"]
            rec = {"model_id": row["model_id"], "task_id": row["task_id"], "path": path, "old_path": info["old"] or "",
                   "status": info["status"], "reviewed": int(path == row["reviewed_file"]),
                   "changed_lines": len(info["added"]) + len(info["removed"])}
            why = classify(path, info)
            if is_source(path):
                name = language_name(path)
                rec.update(language_name=name or "", route="product" if name is None else "research", test=int(is_test(path)))
            if why:
                out.append({**rec, "outcome": why})
                continue
            before = None
            if info["status"] != "added":
                key = (row["repo"], row["start_sha"], info["old"])
                if key not in cache:
                    try:
                        cache[key] = fetch(*key)
                    except Exception:  # counted as fetch_failed
                        cache[key] = None
                    if cache[key] is not None:
                        target = out_dir / "before" / row["task_id"] / info["old"]
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_text(cache[key], encoding="utf-8")
                before = cache[key]
                if before is None:
                    out.append({**rec, "outcome": "fetch_failed"})
                    continue
                rec.update(before_lines=len(before.splitlines()), before_sha256=sha(before))
            after = apply_section(before, info, section)
            if after is None:
                out.append({**rec, "outcome": "apply_failed"})
                continue
            target = out_dir / "after" / row["model_id"] / row["task_id"] / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(after, encoding="utf-8")
            rec.update(after_lines=len(after.splitlines()), after_sha256=sha(after),
                       outcome="too_long" if len(after) > MAX_CHARS else "ok")
            out.append(rec)
        if i % 100 == 0:
            print(f"{i + 1}/{len(rows)}", flush=True)
    with OUT.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    report(out)


def report(out: list[dict]) -> None:
    """Counts only: outcomes, files per run, and unique requests (no scores)."""
    print("outcomes:", dict(Counter(r["outcome"] for r in out)))
    per_run = Counter((r["model_id"], r["task_id"]) for r in out if r["outcome"] == "ok")
    print("ok source files per run:", dict(sorted(Counter(per_run.values()).items())))
    after = {(r["path"], r["after_sha256"]) for r in out if r["outcome"] == "ok"}
    before = {(r["old_path"] or r["path"], r["before_sha256"]) for r in out if r["outcome"] == "ok" and r["status"] != "added"}
    print(f"unique after files {len(after)}, unique before files of modified files {len(before)} (before V6 reuse)")


if __name__ == "__main__":
    main()
