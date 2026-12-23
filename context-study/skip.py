#!/usr/bin/env python3
"""Counts whether an agent looked for similar existing functions after writing its first new one.

usage: skip.py <stream.jsonl> ...   prints one JSON line per file
"skipped" = after the first edit that adds a function to a source file, and before the detector's message (or the end),
no search or read of existing source. Reading a source file this run edited, tests, and command output filters do not count.
Code written through the shell (cat > file, a python or node script, sed -i) counts as an edit. If no edit shows a new function
but source was edited, the first source edit is the starting point; with no source edit "skipped" is null.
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


HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n(.*?)(?:\n\s*\2(?=\s|$)|$)", re.S)
SOURCE_PATH = re.compile(r"\bsrc/[\w./-]+\.ts\b")


def without_heredocs(command: str) -> str:
    return HEREDOC.sub(lambda m: m.group(3) + "\n", command)


def bash_writes(command: str) -> tuple[set[str], str]:
    """Source files a shell command writes, and the text it writes there."""
    files, text = set(), []
    for m in HEREDOC.finditer(command):
        head, body = command[: m.start()].rsplit("\n", 1)[-1] + m.group(3), m.group(4)
        if re.search(r"\b(?:python3?|node|tsx|perl|ruby)\b", head):
            found = set(SOURCE_PATH.findall(body)) if re.search(r"write|['\"]w['\"]", body) else set()
        else:
            found = set(re.findall(r">>?\s*['\"]?(?:\S*/)?(src/[\w./-]+\.ts)", head)) | (set(SOURCE_PATH.findall(head)) if "tee" in head else set())
        if any(SOURCE.search(f) for f in found):
            files |= found
            text.append(body)
    for part in re.findall(r"\b(?:sed|perl)\s+-[a-zA-Z]*i[^\n;&|]*", without_heredocs(command)):
        files |= set(SOURCE_PATH.findall(part))
    for part in re.findall(r"\b(?:python3?|node|tsx)\s+(?:-c|-e)\s+(\"[^\"]*\"|'[^']*')", without_heredocs(command)):
        if "write" in part:
            files |= set(SOURCE_PATH.findall(part))
            text.append(part)
    return {f for f in files if SOURCE.search(f)}, "\n".join(text)


def bash_looks(command: str, own: set[str]) -> bool:
    """True when some command in the line starts by searching or printing existing source, not by filtering output."""
    # Separators inside quotes ("a|b") belong to the search pattern, so they are hidden while splitting.
    hidden = re.sub(r"'[^']*'|\"[^\"]*\"", lambda m: re.sub(r"[|;&\n]", ".", m.group()), without_heredocs(command))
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


def agent_tools(path: str):
    """The agent's tool calls in order, up to the detector's message."""
    for line in open(path, errors="ignore"):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "user" and DETECTOR in json.dumps(event):
            return
        if event.get("type") == "assistant":
            for block in event["message"].get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    yield block["name"], block.get("input") or {}


def writes(tool: str, given: dict) -> tuple[set[str], str]:
    if tool == "Bash":
        return bash_writes(given.get("command", ""))
    target = given.get("file_path", "")
    if tool in ("Write", "Edit", "MultiEdit") and SOURCE.search(target):
        return {target[target.rindex("src/"):]}, added_text(tool, given)
    return set(), ""


def count(path: str) -> dict:
    own: set[str] = set()
    first_edit = first_function = None
    found: list[tuple[int, str]] = []
    for step, (tool, given) in enumerate(agent_tools(path)):
        files, text = writes(tool, given)
        own |= files
        if files and first_edit is None:
            first_edit = step
        if files and first_function is None and NEW_FUNCTION.search(text):
            first_function = step
        if files and tool == "Bash":
            # One command can read, write and then search; only what follows the write is a look after it.
            ends = [m.end() for m in HEREDOC.finditer(given["command"])]
            given = {"command": given["command"][ends[-1]:] if ends else ""}
        if looks(tool, given, own):
            found.append((step, f"{tool}: {json.dumps(without_heredocs(given['command']) if tool == 'Bash' else given)[:160]}"))
    start = first_edit if first_function is None else first_function
    after = [text for step, text in found if start is not None and step >= start]
    return {"file": path.split("/")[-1], "wrote": first_function is not None, "edited": first_edit is not None, "looks_before": len(found) - len(after),
            "looks_after": len(after), "skipped": None if start is None else not after, "examples": after[:3]}


for name in sys.argv[1:]:
    print(json.dumps(count(name)))
