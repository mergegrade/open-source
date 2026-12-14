"""R5: the two versions of a task's documents, with the confirmed maintainability rules and without them.

Usage:
  python3 r5_docs.py prepare CLONES_DIR DATA_DIR
      for every task in r5-tasks.csv, reads the documents at the task's base commit from
      CLONES_DIR/<owner>__<name> and writes DATA_DIR/docs/<task>/with/<path> and .../without/<path>
      (document texts stay outside this repository), and r5-docs-manifest.csv here
      (task, path, version, sha256, lines, removed_lines, rules_matched, delivered) and
      r5-task-rules.csv (task, n, rule): the rules each task's runs are read against.

The pure parts (which lines a quoted rule covers, the text without them, what root CLAUDE.md must
import so that Claude Code reads every document) are tested in test_r5.py.
"""
import csv
import hashlib
import posixpath
import random
import re
import subprocess
import sys
from pathlib import Path

import r2_reaudit
from r1_detect import classify
from r2_classify import normalize

HERE = Path(__file__).resolve().parent
START = 40
MIN_CONTAINED = 20
MIN_CONTINUATION = 8
MIN_START = 12
SEED = 20261216
MAX_JUDGED_RULES = 30
LIST_ITEM = re.compile(r"\s*([-*+]|\d+[.)])\s")
IMPORT_NOTE = "<!-- r5: read every instruction file of this repository -->"


def body_of(cleaned):
    """A normalized line without its list, quote, heading or table marks and its closing full stop."""
    return cleaned.lstrip("-+>#| ").rstrip(".… ").strip()


def rule_line_indexes(quote, lines):
    """The indexes of the lines that carry a quoted rule.

    The first line that holds the first 40 normalized characters of the quote, or that the quote
    starts with (a rule wrapped over lines), plus the lines right after it while they are wholly
    inside the quote, plus, for a list item, its indented continuation lines (the quote stops at
    200 characters; the item may not). When no line holds the start, every line of 20 or more normalized characters
    that is wholly inside the quote.
    """
    wanted = normalize(quote.rstrip(".… "))
    start = wanted[:START]
    cleaned = [normalize(line) for line in lines]
    bodies = [body_of(text) for text in cleaned]

    def opens(i):
        return bool(start) and (start in cleaned[i] or (len(bodies[i]) >= MIN_START and wanted.startswith(bodies[i])))

    first = next((i for i in range(len(lines)) if opens(i)), None)
    if first is None:
        return [i for i, text in enumerate(bodies) if len(text) >= MIN_CONTAINED and text in wanted]
    found = [first]
    for i in range(first + 1, len(lines)):
        if len(bodies[i]) < MIN_CONTINUATION or bodies[i] not in wanted:
            break
        found.append(i)
    if LIST_ITEM.match(lines[first]):  # the rest of a list item whose quote was cut short
        for i in range(found[-1] + 1, len(lines)):
            if not lines[i].strip() or not lines[i][:1].isspace() or LIST_ITEM.match(lines[i]):
                break
            found.append(i)
    return found


def strip_rules(text, quotes):
    """(text without the lines the quotes cover, removed line count, indexes of the quotes found)."""
    lines = text.splitlines(keepends=True)
    bare = [line.rstrip("\r\n") for line in lines]
    removed, matched = set(), []
    for number, quote in enumerate(quotes):
        hit = rule_line_indexes(quote, bare)
        if hit:
            matched.append(number)
            removed.update(hit)
    kept = "".join(line for i, line in enumerate(lines) if i not in removed)
    return kept, len(removed), matched


def loads_itself(path):
    """Whether Claude Code reads this path without an import: root CLAUDE.md and .claude/rules."""
    low = path.lower()
    return low == "claude.md" or low.startswith(".claude/rules/")


def imports_needed(claude_md, texts):
    """Agent-file paths root CLAUDE.md has to import so that Claude Code reads them.

    `texts` maps each root-scope agent-file path to its text (nested files are left to Claude Code's
    own loading). A path is skipped when Claude Code reads it on its
    own, when root CLAUDE.md already names it as @path, or when it is the same text as root CLAUDE.md.
    """
    current = claude_md or ""
    named = set(re.findall(r"@([\w./\-]+)", current))
    return sorted(path for path, text in texts.items()
                  if not loads_itself(path) and path not in named and text != current)


def with_imports(claude_md, paths):
    """Root CLAUDE.md with one @path line per missing import; unchanged when nothing is missing."""
    if not paths:
        return claude_md
    head = (claude_md or "").rstrip("\n")
    block = "\n".join([IMPORT_NOTE, *(f"@{path}" for path in paths)])
    return f"{head}\n\n{block}\n" if head else f"{block}\n"


def git_text(clone, spec):
    done = subprocess.run(["git", "-C", str(clone), "show", spec], capture_output=True)
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def document_paths(clone, commit):
    """(documents, links): every path of the tree that R1's detector calls an agent file or a policy
    document, as path → (kind, scope); and the symbolic links among them, as path → target."""
    listing = subprocess.run(["git", "-C", str(clone), "-c", "core.quotePath=false", "ls-tree", "-r", commit],
                             capture_output=True, check=True).stdout.decode("utf-8", "replace").splitlines()
    found, links = {}, {}
    for line in listing:
        meta, _, name = line.partition("\t")
        hit = classify(name)
        if not hit or hit[2] == "excluded":
            continue
        if meta.startswith("120000"):
            target = (git_text(clone, f"{commit}:{name}") or "").strip()
            links[name] = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
        else:
            found[name] = (hit[0], hit[2])
    return found, links


def repo_quotes(repo):
    """The confirmed maintainability rules of a repository: (rule number, quote, in an agent file)."""
    docs = {row["doc_id"]: row for row in csv.DictReader((HERE / "r2-docs.csv").open())}
    rules = r2_reaudit.load_rules()
    categories = r2_reaudit.aside_categories()
    out = []
    for number, rule in enumerate(rules, 1):
        doc = docs[rule["doc_id"]]
        if doc["repo"] == repo and categories.get(number) == "maintainability":
            out.append((number, rule["quote"], doc["kind"] == "agent"))
    return out


def versions(clone, commit, quotes):
    """The documents of a base commit in both versions.

    Returns (files, stats): files maps path → (with text, without text) for every path that differs
    from the tree or between versions; stats holds, per document, removed lines and matched rules,
    and the set of matched rule numbers over agent files.
    """
    found, links = document_paths(clone, commit)
    kinds = {path: kind for path, (kind, _) in found.items()}
    texts = {path: git_text(clone, f"{commit}:{path}") for path in kinds}
    texts = {path: text for path, text in texts.items() if text is not None}
    plain = [quote for _, quote, _ in quotes]
    without, stats, agent_rules, all_rules = {}, [], set(), set()
    for path, text in sorted(texts.items()):
        kept, removed, matched = strip_rules(text, plain)
        without[path] = kept
        numbers = {quotes[i][0] for i in matched}
        all_rules |= numbers
        if kinds[path] == "agent":
            agent_rules |= numbers
        stats.append({"path": path, "kind": kinds[path], "lines": len(text.splitlines()), "removed_lines": removed,
                      "rules_matched": len(numbers)})
    agent_texts = {path: text for path, text in texts.items() if found[path] == ("agent", "root")}
    # Root CLAUDE.md may be a link to another document; the imports then go into that document.
    root = next((path for path in [*texts, *links] if path.lower() == "claude.md"), None)
    root = links.get(root, root)
    needed = [path for path in imports_needed(texts.get(root) if root else None, agent_texts) if path != root]
    files = {path: (texts[path], without[path]) for path in texts if texts[path] != without[path]}
    if needed:
        name = root or "CLAUDE.md"
        files[name] = (with_imports(texts.get(name), needed), with_imports(without.get(name), needed))
    return files, {"documents": stats, "agent_rules": sorted(agent_rules), "all_rules": sorted(all_rules), "imports": needed}


def judged_rules(task, numbers, quote_of, limit=MAX_JUDGED_RULES, seed=SEED):
    """The rules a task's two runs are read against: the matched rules, one per distinct wording,
    at most 30 by a draw seeded with the task id, in rule-number order."""
    seen, distinct = set(), []
    for number in sorted(numbers):
        key = normalize(quote_of[number])
        if key not in seen:
            seen.add(key)
            distinct.append(number)
    if len(distinct) > limit:
        distinct = sorted(random.Random(f"{seed}:{task}").sample(distinct, limit))
    return distinct


def clone_of(clones, repo):
    return Path(clones) / repo.replace("/", "__")


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def prepare(clones, data_dir):
    tasks = list(csv.DictReader((HERE / "r5-tasks.csv").open()))
    rows, rule_rows = [], []
    for task in tasks:
        quotes = repo_quotes(task["repo"])
        files, stats = versions(clone_of(clones, task["repo"]), task["base"], quotes)
        chosen = judged_rules(task["task"], stats["all_rules"], {number: quote for number, quote, _ in quotes})
        rule_rows += [{"task": task["task"], "n": n, "rule": number} for n, number in enumerate(chosen, 1)]
        by_path = {row["path"]: row for row in stats["documents"]}
        for path, pair in sorted(files.items()):
            for version, text in zip(("with", "without"), pair):
                target = Path(data_dir) / "docs" / task["task"] / version / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
                info = by_path.get(path, {})
                rows.append({"task": task["task"], "path": path, "version": version, "sha256": digest(text),
                             "lines": len(text.splitlines()), "removed_lines": info.get("removed_lines", 0),
                             "rules_matched": info.get("rules_matched", 0), "delivered": int(IMPORT_NOTE in text)})
    with (HERE / "r5-docs-manifest.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=["task", "path", "version", "sha256", "lines", "removed_lines", "rules_matched", "delivered"])
        writer.writeheader()
        writer.writerows(rows)
    with (HERE / "r5-task-rules.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=["task", "n", "rule"])
        writer.writeheader()
        writer.writerows(rule_rows)
    print(f"{len(tasks)} tasks, {len(rows)} document files written under {data_dir}/docs, {len(rule_rows)} judged rules")


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "prepare":
        return prepare(sys.argv[2], sys.argv[3])
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
