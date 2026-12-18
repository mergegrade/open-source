"""Pure helpers for T4: parse a first-parent log, follow a file's family, pick the windows.

Nothing here touches Git or the network; t4_collect.py feeds it text. See PREREGISTRATION-T4.md.
"""
import re
from datetime import datetime, timedelta

SOURCE_SUFFIXES = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py")
BOT = re.compile(r"\[bot\]|dependabot|renovate|github-actions|semantic-release|greenkeeper", re.I)
FIX = re.compile(r"\b(fix(es|ed)?|bug(s|fix)?|hotfix|revert(s|ed)?|regression)\b", re.I)
TEST = re.compile(
    r"(^|/)(tests?|__tests__|specs?|e2e|fixtures|__mocks__|__snapshots__)/"
    r"|\.(test|spec)\.[a-z]+$|(^|/)test_[^/]+\.py$|_test\.py$", re.I)
GENERATED = re.compile(r"(^|/)(dist|build|vendor|node_modules|generated)/|\.min\.js$|\.generated\.|\.d\.ts$", re.I)

LOG_FORMAT = "%x01%H%x09%P%x09%cI%x09%ae%x09%an%x09%s"
MAX_FILES = 50          # a change touching more files is left out of the windows
WINDOW_CHANGES = 10
WINDOW_DAYS = 365
REWORK_DAYS = 14
MEMBER_LINES = 10       # a family member shares at least this many lines with what the event deleted
MEMBER_SHARE = 0.5
MEMBER_MIN_CHARS = 8    # shorter lines (braces, "else:") match anything and are not counted
MEMBER_FILES = 15


def is_source(path):
    return path.endswith(SOURCE_SUFFIXES) and not TEST.search(path) and not GENERATED.search(path)


def _count(text):
    return int(text) if text.isdigit() else 0  # "-" marks a binary file


def _entries(body):
    """Yields (lines, old path, new path) from the NUL-separated numstat body of one commit."""
    tokens = body.lstrip("\n").split("\0")
    position = 0
    while position < len(tokens):
        parts = tokens[position].lstrip("\n").split("\t")
        if len(parts) < 3:
            position += 1
            continue
        lines = _count(parts[0]) + _count(parts[1])
        if parts[2]:
            yield lines, parts[2], parts[2]
            position += 1
        else:  # a rename: the old and the new path follow as two tokens
            yield lines, tokens[position + 1], tokens[position + 2]
            position += 3


def parse_log(raw):
    """Commits of `git log -z --numstat -M --format=LOG_FORMAT`, in the order Git printed them."""
    commits = []
    for chunk in raw.split("\x01"):
        if not chunk.strip("\n\0"):
            continue
        header, _, body = chunk.partition("\0")
        sha, _parents, date, address, name, subject = (header.split("\t", 5) + [""] * 6)[:6]
        commits.append({
            "sha": sha,
            "date": datetime.fromisoformat(date),
            "bot": bool(BOT.search(address) or BOT.search(name)),
            "fix": bool(FIX.search(subject)),
            "revert": subject.startswith("Revert"),
            "files": list(_entries(body)),
        })
    return commits


def countable(text):
    return [line.strip() for line in text.splitlines() if len(line.strip()) >= MEMBER_MIN_CHARS]


def family_members(deleted_text, added_files):
    """Paths among `added_files` ({path: text}) that received the lines the event deleted."""
    deleted = set(countable(deleted_text))
    members = []
    for path, text in added_files.items():
        lines = countable(text)
        matched = sum(1 for line in lines if line in deleted)
        if matched >= MEMBER_LINES and matched >= MEMBER_SHARE * len(lines):
            members.append(path)
    return members


def _walk(commits, indexes, tracked, backward):
    """Lines changed in the tracked paths for each commit index, following renames."""
    touched = {}
    for index in indexes:
        lines, others, renames = 0, 0, []
        for count, old, new in commits[index]["files"]:
            name = new if backward else old
            if name in tracked or (not backward and new in tracked):
                lines += count
                if old != new:
                    renames.append((new, old) if backward else (old, new))
            elif is_source(new):
                others += 1
        for gone, kept in renames:
            tracked.discard(gone)
            tracked.add(kept)
        if lines:
            touched[index] = (lines, others)
    return touched


def family_touches(commits, event, path, members):
    """{commit index: (family lines, other source files)} around the event; commits oldest first."""
    earlier_name = next((old for _, old, new in commits[event]["files"] if new == path), path)
    before = _walk(commits, range(event - 1, -1, -1), {earlier_name}, backward=True)
    after = _walk(commits, range(event + 1, len(commits)), {path, *members}, backward=False)
    return {**before, **after}


def _eligible(commit):
    return not commit["bot"] and len(commit["files"]) <= MAX_FILES


def _pick(commits, touched, indexes, event_date):
    picked = []
    for index in indexes:
        if index not in touched or not _eligible(commits[index]):
            continue
        if abs(commits[index]["date"] - event_date) > timedelta(days=WINDOW_DAYS):
            continue
        picked.append(index)
        if len(picked) == WINDOW_CHANGES:
            break
    return picked


def windows(commits, event, touched):
    """Indexes of the before and after windows, nearest change first."""
    date = commits[event]["date"]
    before = _pick(commits, touched, range(event - 1, -1, -1), date)
    after = _pick(commits, touched, range(event + 1, len(commits)), date)
    return before, after


def reworked(commits, event, touched, index):
    """True when a later change to the family within 14 days is a fix (before the event: only followers before it)."""
    last = event if index < event else len(commits)
    limit = commits[index]["date"] + timedelta(days=REWORK_DAYS)
    return any(follower in touched and commits[follower]["fix"] and commits[follower]["date"] <= limit
               for follower in range(index + 1, last))


def window_rows(commits, event, touched):
    """One dict per window change: the numbers and flags that t4-commits.csv stores."""
    rows = []
    for window, indexes in zip(("before", "after"), windows(commits, event, touched)):
        for order, index in enumerate(indexes, start=1):
            commit = commits[index]
            lines, others = touched[index]
            rows.append({
                "window": window, "order": order, "sha": commit["sha"],
                "date": commit["date"].date().isoformat(), "lines": lines,
                "commit_files": len(commit["files"]), "other_sources": others,
                "fix": int(commit["fix"]), "revert": int(commit["revert"]),
                "rework": int(reworked(commits, event, touched, index)),
            })
    return rows
