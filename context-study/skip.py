#!/usr/bin/env python3
"""Counts whether an agent looked for similar existing functions after writing its first new one.

usage: skip.py <stream.jsonl> ...   prints one JSON line per file
"skipped" = after the first edit that adds a function to a source file, and before the detector's message (or the end),
no search or read of existing source. Reading a source file this run edited, tests, and command output filters do not count.
"""
from __future__ import annotations

import json, re, sys

DETECTOR = "twins.mjs found added code"
NEW_FUNCTION = re.compile(r"\bfunction\s*\*?\s*\w+|\b(?:const|let)\s+\w+\s*(?::[^=\n]+)?=\s*(?:async\s*)?(?:<[^>]*>\s*)?(?:\([^;]*?\)|\w+)\s*(?::[^=\n]+)?=>")
SOURCE = re.compile(r"(?:^|/)src/(?!.*\.(?:test|spec)\.ts$).*\.ts$")
SEARCH = re.compile(r"^(?:rtk\s+)?(?:grep|rg|egrep|find|ls|cat|head|tail|sed\s+-n|awk|git\s+grep|git\s+show)\b")


def added_text(tool: str, given: dict) -> str:
    if tool == "Write":
        return given.get("content", "")
    if tool == "Edit":
        old = set(given.get("old_string", "").splitlines())
        return "\n".join(line for line in given.get("new_string", "").splitlines() if line not in old)
    return "\n".join(added_text("Edit", e) for e in given.get("edits", []))


def bash_looks(command: str, own: set[str]) -> bool:
    """True when some command in the line starts by searching or printing existing source, not by filtering output."""
    # Separators inside quotes ("a|b") belong to the search pattern, so they are hidden while splitting.
    hidden = re.sub(r"'[^']*'|\"[^\"]*\"", lambda m: re.sub(r"[|;&\n]", ".", m.group()), command)
    for part in re.split(r"&&|\|\||;|\n", hidden):
        first = part.strip().split("|")[0].strip()
        if not SEARCH.match(first):
            continue
        paths = [p.strip("'\"") for p in re.findall(r"[\w./*'\"-]*\bsrc\b[\w./*'\"-]*", first)]
        if any(not any(p.endswith(o) for o in own) and ".test." not in p for p in paths):
            return True
        if re.match(r"^(rg|git\s+grep)\b", first) and not paths and not re.search(r"\btest/|\bdocs?/", first):
            return True
    return False


def looks(tool: str, given: dict, own: set[str]) -> bool:
    if tool == "Read":
        path = given.get("file_path", "")
        return bool(SOURCE.search(path)) and not any(path.endswith(o) for o in own)
    if tool in ("Grep", "Glob"):
        where = " ".join(str(given.get(k) or "") for k in ("path", "glob") + (("pattern",) if tool == "Glob" else ()))
        if any(o in where for o in own):
            return False
        return not re.search(r"(?:^|[/ ])(?:test|docs)(?:/|$| )", where) or "src" in where
    if tool == "Bash":
        return bash_looks(given.get("command", ""), own)
    return tool in ("Task", "Agent")


def count(path: str) -> dict:
    own: set[str] = set()
    wrote, before, after = False, 0, []
    for line in open(path, errors="ignore"):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "user" and DETECTOR in json.dumps(event):
            break
        if event.get("type") != "assistant":
            continue
        for block in event["message"].get("content") or []:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            tool, given = block["name"], block.get("input") or {}
            if tool in ("Write", "Edit", "MultiEdit"):
                target = given.get("file_path", "")
                if SOURCE.search(target):
                    own.add(target[target.rindex("src/"):])
                    wrote = wrote or bool(NEW_FUNCTION.search(added_text(tool, given)))
            elif looks(tool, given, own):
                if wrote:
                    after.append(f"{tool}: {json.dumps(given)[:160]}")
                else:
                    before += 1
    return {"file": path.split("/")[-1], "wrote": wrote, "looks_before": before, "looks_after": len(after), "skipped": wrote and not after, "examples": after[:3]}


for name in sys.argv[1:]:
    print(json.dumps(count(name)))
