"""R2 labeller: ask Claude Code (headless, no tools) for the maintainability rules of each document.

Usage: python3 r2_classify.py DATA_DIR [--limit REPOS] [--jobs N]

Reads r2-docs.csv and r2-prompt.md beside this script, fetches each text at its recorded
commit, checks its SHA-256, and appends to r2-rules.jsonl and r2-done.jsonl (resumable).
Texts are cached in DATA_DIR, outside the repository, and are never committed.
"""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import tempfile
import threading
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "claude-sonnet-5-5"
MAX_CHARS = 48_000
CRITERIA = {"cohesion", "readability_size", "naming", "error_handling", "types", "testability", "comments",
            "dead_code_duplication", "file_length", "simplicity", "other"}
COUNT_KEYS = ("commands", "process", "format", "other")
TYPE_NAMES = {"agent": "agent instruction file", "contributing": "contributing guide",
              "style_guide": "style guide", "ai_policy": "AI policy"}
NO_TOOLS = "Bash,Edit,Write,Read,Glob,Grep,WebFetch,WebSearch,NotebookEdit,Task"
LOCK = threading.Lock()


def normalize(text):
    """Lowercase, drop markdown emphasis marks and collapse whitespace, for quote matching."""
    return re.sub(r"\s+", " ", re.sub(r"[*_`]", "", text)).strip().lower()


def quote_in(quote, text):
    cleaned = normalize(quote.rstrip(".… "))
    return bool(cleaned) and cleaned in normalize(text)


def fetch(doc, data_dir):
    """Return the document text at its recorded commit, or None when it cannot be verified."""
    cached = data_dir / "texts" / f"{doc['doc_id']}.txt"
    if cached.exists():
        raw = cached.read_bytes()
    else:
        url = (f"https://raw.githubusercontent.com/{doc['repo']}/{doc['commit']}/"
               + urllib.parse.quote(doc["fetch_path"]))
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                raw = response.read()
        except OSError:
            return None
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(raw)
    if hashlib.sha256(raw).hexdigest() != doc["sha256"]:
        return None
    return raw.decode("utf-8", "replace")


def pack(docs):
    """Group one repository's documents into calls of at most MAX_CHARS characters."""
    calls, current, size = [], [], 0
    for doc in docs:
        length = len(doc["text"])
        if current and size + length > MAX_CHARS:
            calls.append(current)
            current, size = [], 0
        current.append(doc)
        size += length
    if current:
        calls.append(current)
    return calls


def build_prompt(instructions, docs):
    parts = [instructions.strip(), ""]
    for doc in docs:
        kind = TYPE_NAMES["agent"] if doc["kind"] == "agent" else TYPE_NAMES[doc["class"]]
        body = doc["text"].replace("</document>", "< /document>")
        parts.append(f'<document id="{doc["doc_id"]}" type="{kind}" path="{doc["path"]}">\n{body}\n</document>\n')
    return "\n".join(parts)


def ask(prompt):
    """One headless Claude Code call in an empty directory; returns (reply text, list price)."""
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(
            ["claude", "-p", "--model", MODEL, "--output-format", "json", "--setting-sources", "project",
             "--strict-mcp-config", "--no-session-persistence", "--disallowedTools", NO_TOOLS],
            input=prompt, capture_output=True, text=True, timeout=900, cwd=empty, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"claude exited {done.returncode}: {done.stderr[:300]}")
    out = json.loads(done.stdout)
    return out.get("result") or "", out.get("total_cost_usd") or 0.0


def parse_reply(reply, docs):
    """Return {doc_id: (kept rules, dropped count, counts)} or None when the reply does not parse."""
    start, end = reply.find("{"), reply.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        entries = json.loads(reply[start:end + 1])["documents"]
    except (ValueError, KeyError, TypeError):
        return None
    texts = {doc["doc_id"]: doc["text"] for doc in docs}
    parsed = {}
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict) or entry.get("id") not in texts:
            continue
        kept, dropped = [], 0
        for rule in entry.get("maintainability") or []:
            quote = str(rule.get("quote", "")) if isinstance(rule, dict) else ""
            if not quote_in(quote, texts[entry["id"]]):
                dropped += 1
                continue
            criterion = rule.get("criterion") if rule.get("criterion") in CRITERIA else "other"
            kept.append({"quote": quote[:200], "criterion": criterion,
                         "checkable": "yes" if rule.get("checkable") == "yes" else "no"})
        counts = entry.get("counts") if isinstance(entry.get("counts"), dict) else {}
        parsed[entry["id"]] = (kept, dropped, {k: int(counts.get(k) or 0) for k in COUNT_KEYS})
    return parsed if set(parsed) == set(texts) else None


def record(docs, parsed, cost, status):
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with LOCK:
        with (HERE / "r2-rules.jsonl").open("a") as rules, (HERE / "r2-done.jsonl").open("a") as done:
            for doc in docs:
                kept, dropped, counts = parsed.get(doc["doc_id"], ([], 0, dict.fromkeys(COUNT_KEYS, 0)))
                for rule in kept:
                    rules.write(json.dumps({"doc_id": doc["doc_id"], **rule}, ensure_ascii=False) + "\n")
                done.write(json.dumps({"doc_id": doc["doc_id"], "repo": doc["repo"], "status": status,
                                       "maintainability": len(kept), "dropped": dropped, **counts,
                                       "cut": doc["cut"], "cost": round(cost / len(docs), 5), "at": stamp}) + "\n")


def classify_call(instructions, docs):
    prompt = build_prompt(instructions, docs)
    cost = 0.0
    for _ in range(2):
        try:
            reply, price = ask(prompt)
        except (RuntimeError, ValueError, subprocess.TimeoutExpired):
            continue
        cost += price
        parsed = parse_reply(reply, docs)
        if parsed is not None:
            record(docs, parsed, cost, "ok")
            return
    record(docs, {}, cost, "failed")


def classify_repo(instructions, rows, data_dir):
    ready, missing = [], []
    for row in rows:
        text = fetch(row, data_dir)
        if text is None:
            missing.append({**row, "cut": 0})
            continue
        ready.append({**row, "text": text[:MAX_CHARS], "cut": int(len(text) > MAX_CHARS)})
    if missing:
        record(missing, {}, 0.0, "fetch_failed")
    for docs in pack(ready):
        classify_call(instructions, docs)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("--limit", type=int, default=0, help="only the first N repositories still to do")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    instructions = (HERE / "r2-prompt.md").read_text()
    done_path = HERE / "r2-done.jsonl"
    done = {json.loads(line)["doc_id"] for line in done_path.open()} if done_path.exists() else set()
    by_repo = {}
    for row in csv.DictReader((HERE / "r2-docs.csv").open()):
        if not row["duplicate_of"] and row["doc_id"] not in done:
            by_repo.setdefault(row["repo"], []).append(row)
    todo = sorted(by_repo.items())
    if args.limit:
        todo = todo[:args.limit]
    print(len(todo), "repositories to label,", len(done), "documents already done", flush=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda item: classify_repo(instructions, item[1], args.data_dir), todo))
    cost = sum(json.loads(line)["cost"] for line in done_path.open()) if done_path.exists() else 0.0
    print(f"done; list price so far US${cost:.2f}")


if __name__ == "__main__":
    main()
